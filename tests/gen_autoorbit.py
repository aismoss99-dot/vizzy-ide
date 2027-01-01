import xml.etree.ElementTree as ET
from xml.dom import minidom

_id = [0]
def nid():
    _id[0] += 1
    return str(_id[0])

def E(tag, attrs=None, children=()):
    e = ET.Element(tag, {k: str(v) for k, v in (attrs or {}).items()})
    for c in children:
        e.append(c)
    return e

def V(name):            return E('Variable', {'list':'false','local':'false','variableName':name})
def N(x):               return E('Constant', {'number':x})
def T(s):               return E('Constant', {'text':s})
def B(v):               return E('Constant', {'style':'true','bool':'true'}) if v else E('Constant', {'style':'false','bool':'false'})
def CP(prop, style=None):
    style = style or ('prop-orbit' if prop.startswith('Orbit.') else 'prop-time' if prop.startswith('Time.') else 'prop-name')
    return E('CraftProperty', {'property':prop,'style':style})
def PLANET_RADIUS(): return E('Planet', {'op':'radius','style':'planet'}, [CP('Orbit.Planet')])

BIN = {'+':'op-add','-':'op-sub','*':'op-mul','/':'op-div','^':'op-exp','max':'op-max','min':'op-min'}
def BIN_(op, a, b): return E('BinaryOp', {'op':op,'style':BIN[op]}, [a, b])
CMP = {'=':'op-eq','g':'op-gt','ge':'op-gte','l':'op-lt','le':'op-lte'}
def CMP_(op, a, b): return E('Comparison', {'op':op,'style':CMP[op]}, [a, b])
def AND(a, b): return E('BoolOp', {'op':'and','style':'op-and'}, [a, b])
def MATH(fn, a): return E('MathFunction', {'function':fn,'style':'op-math'}, [a])

def SETV(name, expr):  return E('SetVariable', {'id':nid(),'style':'set-variable'}, [V(name), expr])
def SETIN(inp, expr):  return E('SetInput', {'input':inp,'style':'set-input','id':nid()}, [expr])
def SETH(prop, expr):  return E('SetTargetHeading', {'property':prop,'style':'set-heading','id':nid()}, [expr])
def MSG(text):         return E('DisplayMessage', {'id':nid(),'style':'display'}, [T(text), N('5')])
def WAITS(sec):        return E('WaitSeconds', {'id':nid(),'style':'wait-seconds'}, [sec if not isinstance(sec,str) else N(sec)])
def WAITU(cond):       return E('WaitUntil', {'id':nid(),'style':'wait-until'}, [cond])
def IF(cond, body):    return E('If', {'id':nid(),'style':'if'}, [cond, E('Instructions', {}, body)])
def WHILE(cond, body): return E('While', {'id':nid(),'style':'while'}, [cond, E('Instructions', {}, body)])
def LOCK(ind):         return E('LockNavSphere', {'indicatorType':ind,'style':'lock-nav-sphere','id':nid()})
def NOTE(text):        return E('Comment', {'style':'comment','id':nid()}, [E('Constant', {'text':text,'style':'comment-text','canReplace':'false'})])

def clamp01(x):
    return BIN_('min', N('1'), BIN_('max', N('0'), x))

# ---- parameters (name, value) -------------------------------------------------
PARAMS = [
    ('pHdg',        '90',    'launch azimuth, compass degrees (90 = east)'),
    ('pTgtAlt',     '200000','target orbit altitude m (apoapsis and periapsis)'),
    ('pTurnStart',  '1000',  'altitude m where the pitch program starts'),
    ('pTurnEnd',    '60000', 'altitude m where the pitch program ends'),
    ('pPitchEnd',   '10',    'pitch deg at pTurnEnd (90 = vertical)'),
    ('pBurnLead',   '20',    'start circularization this many seconds before apoapsis'),
    ('pCircTol',    '3000',  'circularization done when periapsis >= pTgtAlt - pCircTol'),
    ('pMaxT',       '1800',  'absolute mission time limit s (abort)'),
    ('pDt',         '0.1',   'guidance loop period s'),
]
STATE = [('AscFrac','0')]

# ---- main thread ----------------------------------------------------------------
asc_cond = AND(CMP_('l', CP('Orbit.Apoapsis'), V('pTgtAlt')),
               CMP_('l', CP('Time.TimeSinceLaunch'), V('pMaxT')))

frac_expr = clamp01(BIN_('/',
                BIN_('-', CP('Altitude.ASL'), V('pTurnStart')),
                BIN_('-', V('pTurnEnd'), V('pTurnStart'))))
pitch_expr = BIN_('-', N('90'),
                  BIN_('*', V('AscFrac'), BIN_('-', N('90'), V('pPitchEnd'))))

thread = [
    E('Event', {'id':nid(),'event':'FlightStart','style':'flight-start','pos':'-10,-20'}),
    NOTE('---- auto ascent to orbit (point of view: launch, gravity turn, coast, circularize) ----'),
    MSG('Auto-insertion armed. Launching to pTgtAlt; circularization follows apoapsis.'),
    SETH('heading', V('pHdg')),
    SETH('pitch', N('90')),
    SETIN('throttle', N('1')),
    SETV('AscFrac', N('0')),
    NOTE('---- ascent: follow pitch program until apoapsis reaches the target ----'),
    WHILE(asc_cond, [
        SETV('AscFrac', frac_expr),
        SETH('pitch', pitch_expr),
        WAITS(V('pDt')),
    ]),
    SETIN('throttle', N('0')),
    NOTE('---- reached apoapsis target: coast prograde, then circularize at apoapsis ----'),
    IF(CMP_('ge', CP('Orbit.Apoapsis'), V('pTgtAlt')), [
        MSG('Cutoff. Coasting prograde to apoapsis.'),
        LOCK('Prograde'),
        WAITU(E('BoolOp', {'op':'or','style':'op-or'}, [
            CMP_('le', CP('Orbit.TimeToApoapsis'), V('pBurnLead')),
            CMP_('ge', CP('Orbit.Periapsis'), BIN_('-', V('pTgtAlt'), V('pCircTol')))])),
        SETIN('throttle', N('1')),
        WHILE(AND(CMP_('l', CP('Orbit.Periapsis'), BIN_('-', V('pTgtAlt'), V('pCircTol'))),
                  CMP_('l', CP('Time.TimeSinceLaunch'), V('pMaxT'))), [
            WAITS(V('pDt')),
        ]),
        SETIN('throttle', N('0')),
        MSG('Orbit achieved. Circularization complete.'),
    ]),
    IF(CMP_('l', CP('Orbit.Apoapsis'), V('pTgtAlt')), [
        SETIN('throttle', N('0')),
        MSG('Auto-insertion FAILED: target apoapsis not reached (check stages/fuel or pMaxT).'),
    ]),
]

variables = [E('Variable', {'name':n,'number':v}) for n, v, _ in PARAMS] + \
            [E('Variable', {'name':n,'number':v}) for n, v in STATE]

root = E('Program', {'name':'Auto Orbit Insertion v1 - Gravity turn + prograde coast + circularize at apoapsis'}, [
    E('Variables', {}, variables),
    E('Instructions', {}, thread),
    E('Expressions', {}),
])
ET.indent(root, space='  ')
xml = '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding='unicode') + '\n'
import os
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'AutoOrbit_Vizzy.xml'), 'w', encoding='utf-8').write(xml)
print('written', len(xml), 'bytes; ids used', _id[0])
