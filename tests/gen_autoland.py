"""Embed an automatic Luna landing FlightProgram into SimpleBeast.xml.

Text-level insertion keeps the original bytes (BOM, CRLF, existing threads) intact.
Inserted: Program Variables + one new FlightStart thread (deorbit -> coast -> powered descent).
"""
import re, sys, xml.etree.ElementTree as ET

SRC = sys.argv[1]
DST = sys.argv[2]

raw = open(SRC, 'rb').read().decode('utf-8-sig')
crlf = '\r\n' in raw
ids = [int(x) for x in re.findall(r' id="(\d+)"', raw)]
_id = [max(ids) + 1]

def nid():
    v = _id[0]; _id[0] += 1; return str(v)

def E(tag, attrs=None, children=()):
    e = ET.Element(tag, {k: str(v) for k, v in (attrs or {}).items()})
    for c in children: e.append(c)
    return e

def V(name):  return E('Variable', {'list': 'false', 'local': 'false', 'variableName': name})
def N(x):     return E('Constant', {'number': x})
def T(s):     return E('Constant', {'text': s, 'style': 'comment-text', 'canReplace': 'false'})
def CP(prop):
    style = 'prop-orbit' if prop.startswith('Orbit.') else 'prop-time' if prop.startswith('Time.') else 'prop-name'
    return E('CraftProperty', {'property': prop, 'style': style})
def PLANET(op): return E('Planet', {'op': op, 'style': 'planet'}, [CP('Orbit.Planet')])

def _num(x):
    return N(x) if isinstance(x, str) else x

BIN = {'+': 'op-add', '-': 'op-sub', '*': 'op-mul', '/': 'op-div', '^': 'op-exp',
       'max': 'op-max', 'min': 'op-min', 'atan2': 'op-atan-2'}
def B(op, a, b): return E('BinaryOp', {'op': op, 'style': BIN[op]}, [_num(a), _num(b)])
CMP = {'g': 'op-gt', 'ge': 'op-gte', 'l': 'op-lt', 'le': 'op-lte'}
def C(op, a, b): return E('Comparison', {'op': op, 'style': CMP[op]}, [_num(a), _num(b)])
def AND(*xs):
    out = xs[0]
    for x in xs[1:]: out = E('BoolOp', {'op': 'and', 'style': 'op-and'}, [out, x])
    return out
def NOT(x): return E('Not', {'style': 'op-not'}, [x])
def MATH(fn, a): return E('MathFunction', {'function': fn, 'style': 'op-math'}, [a])
def DOT(a, b): return E('VectorOp', {'op': 'dot', 'style': 'vec-op-2'}, [a, b])
def CLAMP01(x): return B('min', N('1'), B('max', N('0'), x))

def SETV(name, expr): return E('SetVariable', {'id': nid(), 'style': 'set-variable'}, [V(name), _num(expr)])
def SETIN(v):         return E('SetInput', {'input': 'throttle', 'style': 'set-input', 'id': nid()}, [_num(v)])
def SETH(prop, v):    return E('SetTargetHeading', {'property': prop, 'style': 'set-heading', 'id': nid()}, [_num(v)])
def MSG(text):        return E('DisplayMessage', {'id': nid(), 'style': 'display'}, [T(text), N('6')])
def WAITS(v):         return E('WaitSeconds', {'id': nid(), 'style': 'wait-seconds'}, [_num(v)])
def IF(cond, body):   return E('If', {'id': nid(), 'style': 'if'}, [cond, E('Instructions', {}, body)])
def WHILE(cond, body):return E('While', {'id': nid(), 'style': 'while'}, [cond, E('Instructions', {}, body)])
def LOCK(ind):        return E('LockNavSphere', {'indicatorType': ind, 'style': 'lock-nav-sphere', 'id': nid()})
def SETPART(name, on): return E('SetCraftProperty', {'property': 'Part.SetActivated', 'id': nid(), 'style': 'set-part'},
                                [E('CraftProperty', {'property': 'Part.NameToID', 'style': 'part-id'}, [E('Constant', {'text': name})]),
                                 E('Constant', {'style': 'true', 'bool': 'true' if on else 'false'})])
def SETAG(group, on): return E('SetActivationGroup', {'id': nid(), 'style': 'set-ag'},
                               [E('Constant', {'text': group}), E('Constant', {'style': 'true', 'bool': 'true' if on else 'false'})])
def NOTE(text):       return E('Comment', {'style': 'comment', 'id': nid()}, [T(text)])

# ---- program parameters ------------------------------------------------------
PARAMS = [
    ('A2D',          '57.2957795', 'degrees per radian'),
    ('pTgtPe',       '15000',  'deorbit burn until periapsis altitude <= this (m)'),
    ('pTrigK',       '1.2',    'powered descent trigger safety factor on v^2/(2a)'),
    ('pTrigMin',     '150',    'minimum powered descent trigger height (m)'),
    ('pDecelFrac',   '0.8',    'fraction of available deceleration used by the speed profile'),
    ('pVMax',        '60',     'max descent speed in the profile (m/s)'),
    ('pFinalV',      '1.0',    'final touchdown descent speed (m/s)'),
    ('pKv',          '0.35',   'vertical speed tracking gain (1/s)'),
    ('pTiltMax',     '12',     'max tilt to cancel horizontal speed (deg)'),
    ('pHGain',       '1.0',    'deg of tilt per m/s of horizontal speed'),
    ('pTiltH',       '60',     'tilt is scaled to zero below this height (m)'),
    ('pMaxT',        '3600',   'absolute mission time limit (s)'),
    ('pDt',          '0.1',    'guidance loop period (s)'),
]
STATE = ['Mu', 'Rp', 'Vd', 'Gm', 'Am', 'Hs', 'HN', 'HE', 'HSp', 'Vdes', 'Tilt', 'Hdg', 'Thr']

ALT_ASL = CP('Altitude.ASL')
AGL     = CP('Altitude.AGL')
GROUNDED = CP('Misc.Grounded')
TIME    = CP('Time.TimeSinceLaunch')

def common_descent_state():
    """Vd (descent speed, +down), Gm (local gravity), Am (available net decel)."""
    return [
        SETV('Vd', B('-', N('0'), CP('Vel.VerticalSurfaceVelocity'))),
        SETV('Gm', B('/', V('Mu'), B('^', B('+', V('Rp'), ALT_ASL), N('2')))),
        SETV('Am', B('-', B('/', CP('Performance.MaxActiveEngineThrust'), CP('Performance.Mass')), V('Gm'))),
    ]

def trigger_height():
    return SETV('Hs', B('+',
        B('*', V('pTrigK'), B('/', B('^', B('max', N('0'), V('Vd')), N('2')), B('*', N('2'), B('max', N('0.5'), V('Am'))))),
        V('pTrigMin')))

thread = [
    E('Event', {'id': nid(), 'event': 'FlightStart', 'style': 'flight-start', 'pos': '-20,400'}),
    NOTE('---- Luna auto-land: setup ----'),
    SETV('Mu', B('*', N('6.6743e-11'), PLANET('mass'))),
    SETV('Rp', PLANET('radius')),
    NOTE('---- activate the descent propulsion system (throttleable, stage 11) by part name ----'),
    SETPART('Descent Propulsion System', True),
    MSG('Luna auto-land armed. Descent Propulsion System activated; landing legs on group 8.'),

    NOTE('---- phase A: deorbit burn if periapsis is above target ----'),
    IF(C('g', CP('Orbit.Periapsis'), V('pTgtPe')), [
        LOCK('Retrograde'),
        WAITS('10'),
        SETIN(N('1')),
        WHILE(AND(C('g', CP('Orbit.Periapsis'), V('pTgtPe')), C('l', TIME, V('pMaxT'))), [WAITS(V('pDt'))]),
        SETIN(N('0')),
        MSG('Deorbit burn complete.'),
    ]),

    NOTE('---- phase B: coast retrograde until the powered descent trigger height ----'),
    LOCK('Retrograde'),
    *common_descent_state(), trigger_height(),
    WHILE(AND(C('g', AGL, V('Hs')), C('l', TIME, V('pMaxT'))),
          common_descent_state() + [trigger_height(), WAITS(V('pDt'))]),

    NOTE('---- phase C: powered descent with speed profile, throttle control and horizontal cancel ----'),
    SETAG('8', True),  # Landing Legs group: Crew Cabin group index 7 (1-based 8)
    WHILE(AND(NOT(GROUNDED), C('l', TIME, V('pMaxT')), C('g', V('Am'), N('0'))), [
        *common_descent_state(),
        SETV('HN', DOT(CP('Vel.SurfaceVelocity'), CP('Nav.North'))),
        SETV('HE', DOT(CP('Vel.SurfaceVelocity'), CP('Nav.East'))),
        SETV('HSp', MATH('sqrt', B('+', B('^', V('HN'), N('2')), B('^', V('HE'), N('2'))))),
        SETV('Vdes', B('max', V('pFinalV'),
                       B('min', V('pVMax'),
                         MATH('sqrt', B('*', B('*', N('2'), V('pDecelFrac')), B('*', B('max', N('0'), V('Am')), AGL)))))),
        SETV('Tilt', B('*', B('min', V('pTiltMax'), B('*', V('pHGain'), V('HSp'))), CLAMP01(B('/', AGL, V('pTiltH'))))),
        SETV('Hdg', B('*', V('A2D'), B('atan2', B('-', N('0'), V('HE')), B('-', N('0'), V('HN'))))),
        SETV('Thr', CLAMP01(B('/',
                B('*', CP('Performance.Mass'), B('+', V('Gm'), B('*', V('pKv'), B('-', V('Vd'), V('Vdes'))))),
                B('*', CP('Performance.MaxActiveEngineThrust'), MATH('cos', B('/', V('Tilt'), V('A2D')))))) ),
        SETIN(V('Thr')),
        SETH('pitch', B('-', N('90'), V('Tilt'))),
        SETH('heading', V('Hdg')),
        WAITS(V('pDt')),
    ]),
    SETIN(N('0')),
    IF(GROUNDED, [MSG('Touchdown. Luna auto-land complete.')]),
    IF(NOT(GROUNDED), [MSG('Auto-land ended without touchdown (no thrust, timeout, or engine failure).')]),
]

# ---- build snippets ----------------------------------------------------------
def snippet(el):
    ET.indent(el, space='  ')
    s = ET.tostring(el, encoding='unicode')
    return s.replace('\n', '\r\n') if crlf else s

vars_xml = ''.join(
    snippet(E('Variable', {'name': n, 'number': v})) for n, v, _ in PARAMS
) + ''.join(snippet(E('Variable', {'name': n, 'number': '0'})) for n in STATE)
vars_block = '<Variables>' + vars_xml + '</Variables>'

thread_el = E('Instructions', {}, thread)
thread_xml = snippet(thread_el)

# ---- splice into the craft's Program ----------------------------------------
assert raw.count('<Variables />') == 1, 'expected exactly one empty Variables'
assert raw.count('<Expressions />') == 1, 'expected exactly one empty Expressions'
new = raw.replace('<Variables />', vars_block, 1)
new = new.replace('<Expressions />', thread_xml + '<Expressions />', 1)
# spliced inside <Program name="SimpleBeast Abort v2">, which is the only Program
ET.fromstring(new.encode('utf-8'))  # well-formed check

out = ('\ufeff' if raw is not None else '') + new
open(DST, 'wb').write(out.encode('utf-8'))
print('written', DST, len(out), 'chars; ids now up to', _id[0] - 1)
