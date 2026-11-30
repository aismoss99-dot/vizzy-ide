# FlightScript 1 — Flight Simulation DSL: Syntax, Dictionary and Model Contract

FlightScript is separate from the existing **pure Vizzy DSL** documented in `dsl.md`. The FlightScript source is authoritative. It describes vehicle geometry, physical assumptions, scenario and a sampled controller. Export lowers the supported controller subset into pure Vizzy; it does not make the physical model executable in game blocks.

Save FlightScript source as `.flight`, and pure Vizzy as `.dsl`. The IDE panel keeps them in separate storage. No reverse conversion reconstructs a vehicle or scenario from an exported controller.

**Research model, not calibrated or flight validated. Not for real flight operations, structural certification or safety-critical use.**

Documentation revision: the model-interpretation clarifications below do not change the V8.1.3 runtime. A separate Chinese usage note is available in `FLIGHT-SIMULATION-CAVEATS-ZH.md`.

## Open the integrated panel

- Visual IDE: **Flight Simulation** toolbar button.
- Retro: **Tools → Flight Simulation**; on phones it is also in the existing floating quick-actions menu.
- Use **Source & design**, **Results**, **Event log**, **Convert to pure Vizzy**, and **Language & model rules** in that panel.
- The panel inherits the current IDE palette and typography. English and Chinese text are separate dictionaries; the English interface and documentation use English. Source keywords and SI unit symbols do not change with UI language.
- Pure Vizzy editing, XML/block identity and the pre-existing physics lab remain separate. Running a FlightScript experiment never rewrites the pure Vizzy program.

Three complete, editable examples are included in the panel. Start with the coupled ascent example, or the open-loop example if you want an export that needs no attitude-sensor binding.

## Grammar

```text
flightlab 1
// comment
vehicle {
  radius = 0.05 m
  ...
}
aero {
  ...
}
slosh {
  ...
}
scenario {
  ...
}
controller {
  period = 0.02 s
  throttle = choose(t < 8, 1, 0)
  pitch = pid(error_y, 1.8, 0.04, 0.5, -1, 1)
  yaw = clamp(1.8 * error_z - 0.5 * rate_z, -1, 1)
}
```

The ellipses above are explanatory, not valid source. Use an included example for a complete program.

- The header and all five non-nested sections are required. Each section occurs once.
- Put section-opening/closing braces on their own physical lines, with the section name on the opening line. Put one assignment on each line.
- `//` starts a comment. There are no arbitrary strings, JavaScript evaluation, imports, file/network access or executable configuration fields.
- All fields listed below except optional `scenario.rtol` are required, including parameters of disabled aerodynamic/slosh models. Unknown or duplicate fields are errors, not ignored extensions.
- Configuration values are numeric/vector literals with exact unit suffixes, or `true`/`false` where specified. There is no implicit unit conversion. Dimensionless values need no suffix; a separated `1` suffix is accepted.
- Vectors use square brackets and comma-separated components. Component count follows the field contract, not an icon or a general vector heuristic.
- Source limit: 100,000 characters. Expression token/nesting budgets are enforced.

### Vehicle fields

| Field | Unit / type | Meaning |
|---|---|---|
| radius, wall, length | m | Uniform annular tube outer radius, wall thickness, length |
| density | kg/m^3 | User-supplied uniform density, not measured by the NIST fit |
| temperature | K | Temperature for the material-property diagnostic |
| fixed_mass | kg | Additional main-body equipment mass, excluding fuel and modal mass |
| fixed_inertia | 3 components, kg*m^2 | Additional equipment principal inertia about the same origin/axes |
| fuel_mass | kg | Symmetric main-body fuel, excluding the constant modal mass |
| max_thrust | N | Maximum engine thrust |
| isp | s | Constant specific impulse |
| nozzle_arm | m | Nozzle position is `[-nozzle_arm,0,0]` in body axes |
| gimbal_limit | rad | Per-joint TVC angle limit |
| gimbal_rate | rad/s | Joint rate limit |
| gimbal_tau | s | First-order actuator lag |

Shell mass and principal inertia are computed from the annular geometry. Main dry mass/inertia add the declared equipment values. Initial main mass then adds `fuel_mass`. **Do not count modal slosh mass in fixed mass or fuel again.** Equipment inertia must describe a physically possible distribution at the chosen origin; triangle inequalities are checked, not a full mass-distribution reconstruction.

The tube must be slender enough for the separate Euler–Bernoulli cantilever diagnostic, length/diameter ≥10. The NIST E fit permits 2–295 K. This diagnostic has no flexible-body state and is not a rocket free-flight elastic mode. No thermal-expansion, buckling, yield, fatigue, weld, ablation or failure model is implied.

### Aerodynamic fields

| Field | Unit / type | Meaning |
|---|---|---|
| enabled | Boolean | Explicit model selection |
| area | m^2 | Reference area |
| cd | dimensionless | Axial drag coefficient, ≥0 |
| normal_slope | 1/rad | Equal transverse linear normal-force slope, ≥0 |
| cp_x | m | Pressure-center x offset from main reference |
| reference_length | m | Rate-derivative reference length |
| roll_damping, pitch_damping, yaw_damping | dimensionless | Nondimensional rate derivatives, ≤0 |
| max_mach | dimensionless | Declared bound, ≤0.8 |
| max_angle | rad | Separate absolute alpha/beta bounds, ≤0.35 |

Every coefficient and the CP are **user assumptions**. No measured vehicle-specific coefficient database is bundled. Historical weather does not qualify the coefficient model. At airspeed ≤0.5 m/s the aerodynamic loads are set to zero to avoid using angle/rate-derivative expressions at zero speed; this is an explicit low-speed model switch, not a measured transition.

### Slosh fields

| Field | Unit / type | Meaning |
|---|---|---|
| enabled | Boolean | Include the constant additional modal mass |
| mass | kg | Positive modal point mass; additional to main body/fuel |
| frequency | Hz | Fixed-base oscillator parameter `omega_n=2*pi*frequency`, not the actual coupled-system eigenfrequency |
| damping | dimensionless | Fixed-base damping ratio, [0,1] |
| offset | m | Fixed body-axis x coordinate of the modal mass |
| travel | m | Declared transverse-displacement validity guard |
| initial | 2 components, m | Initial transverse y/z displacement |
| velocity | 2 components, m/s | Initial relative y/z velocity |

When disabled, modal mass is removed, not locked into the body; initial relative coordinates/velocities must be zero. Therefore enabling/disabling the model is not automatically an equal-total-mass comparison. Use conservation and mass-matched model comparisons deliberately.

These are reduced mechanical parameters, not values fitted from the retained Zenodo P1 pressure record. No tank geometry-to-modal-parameter estimator or spacecraft microgravity validation is claimed.

### Scenario fields

| Field | Unit / type | Meaning |
|---|---|---|
| position | 3 components, m | Initial main-body reference position in local ENU |
| velocity | 3 components, m/s | Its ENU velocity |
| quaternion | 4 dimensionless components | Hamilton `[w,x,y,z]`, body to ENU; normalized explicitly |
| omega | 3 components, rad/s | Body angular velocity |
| ground_msl | m | Altitude of the chosen flat ground origin, supported 200–1000 m |
| wind_scale | dimensionless | Multiplier of historical horizontal wind, [0,1]; zero is a counterfactual |
| gravity | m/s^2 | Constant local downward gravity, [0,20]; zero supports numerical conservation experiments |
| duration | s | Absolute syntax ceiling 1800 s; default Compatible runtime profile permits at most 120 s. High/Expert require explicit selection. Physical domain guards still apply. |
| step | s | Adaptive Dormand–Prince 5(4) maximum step, 0.0001–0.005 s; must also resolve gimbal lag and oscillator frequency |
| rtol | 1 | Optional relative local-error tolerance, 1e-12–1e-4; defaults to 1e-8 |
| sample | s | Output interval, 0.001–10 s, also limited by the selected resource profile output budget |

Local horizontal radius and above-ground height are limited to 10 km. Start strictly above the flat reference plane. No launch-pad support, terrain, curvature, rotation, Coriolis or Earth-to-inertial wind transformation is implied. All bodies in this model use the same local ENU frame.

## Controller language

`period` is in seconds, 0.005–0.5. Other controller fields are expressions for throttle [0,1], pitch/yaw [-1,1]. They command finite TVC; they do not directly set attitude. There is no roll actuator.

Allowed operators: unary `+ - !`, arithmetic `+ - * /`, comparisons `< > <= >= == !=`, logical `&& ||`, and parentheses. Comparisons/logical results are scalar 0/1. Logical operators short-circuit. Precedence is conventional; comparisons bind more tightly than equality, then `&&`, then `||`.

Functions:

- `abs(x)`, `sqrt(x)`, `sin(x)`, `cos(x)` — angles are radians.
- `min(a,b)`, `max(a,b)`.
- `clamp(value,lo,hi)` — ordered bounds required.
- `choose(condition,yes,no)` — only the selected branch is evaluated.
- `pid(error,kp,ki,kd,lo,hi)` — each syntactic occurrence has separate state.

PID gains must be nonnegative. First derivative and integral start at zero. Subsequent derivative is `(error - previous_error)/elapsed_control_time`. Candidate integral is `I + error*dt`. If the candidate output is beyond a bound and `ki*error` pushes farther out, that integration step is rejected and output is recomputed with the previous integral. Output is then bounded to `[lo,hi]`. Inactive branch PID state is held; reactivation uses the current control interval, not time since the branch last ran.

All three output expressions read the same sensor snapshot and are applied together. There is no automatic normalized-output clipping except what you explicitly request with `clamp`/PID. Divide-by-zero, non-finite arithmetic and invalid actuator outputs stop the run with diagnostics.

### Sensors

| Names | Meaning |
|---|---|
| t | Relative simulation seconds |
| height | Main-body reference AGL, m |
| mass | Total main plus modal mass, kg |
| airspeed | CP air-relative speed, m/s |
| dynamic_pressure | CP dynamic pressure, Pa |
| error_y, error_z | Body-axis rotation needed to aim body +X at fixed ENU up, rad |
| rate_x, rate_y, rate_z | Body angular velocity, rad/s |
| slosh_y, slosh_z | Relative modal coordinates, m |
| slosh_vy, slosh_vz | Relative modal velocities, m/s |

The current 14 controller sensors do not include horizontal position, vertical velocity, an arbitrary target vector or the full telemetry object. `velocityReferenceENU` and position in exported telemetry are not additional source identifiers. The interface is oriented toward attitude stabilization and simple time/height-based control, not a complete navigation/guidance API. No new sensors are introduced by this documentation update.

No writable design/scenario objects are visible to expressions. Sensor/actuator authority separation is an API contract, not protection against a person modifying local source files.

## Physical equations and coupling

### Frames and aerodynamics

Body +X nose, +Y right, +Z down. The Hamilton quaternion maps body vectors into ENU. The main reference origin O is fixed in the main body and is **assumed to be the main-body COM**, including the concentric main propellant. It is not an arbitrary off-COM body point. Main inertia J is taken about O. O is **not the combined main-body-plus-modal system COM**. For main mass M and enabled modal mass m at `s=[x0,eta_y,eta_z]`, the combined COM displacement in body coordinates is `r_G/O=m*s/(M+m)`. M includes remaining main propellant but excludes m. Telemetry distinguishes reference and combined-COM positions. Fuel depletion changes M and J while leaving the assumed main-body COM at O; it can still move the combined COM by changing that mass ratio.

The frozen NOAA IGRA2.2 Salem profile supplies log-pressure / linear-temperature / linear horizontal-wind interpolation versus approximate geometric MSL height. `hMSL=ground_msl+r_z`; dry density `rho=p/(287.05*T)`; vertical wind is assumed zero. No extrapolation or >1 km observation-gap interpolation. This is historical drifting-balloon weather, not instantaneous collocated launch weather.

For CP offset `c=[cp_x,0,0]` and body-to-ENU rotation R:

```text
v_cp = R^T * (v_reference - wind_ENU) + omega × c
alpha = atan2(v_cp_z, v_cp_x)
beta  = atan2(v_cp_y, hypot(v_cp_x,v_cp_z))
qbar  = rho * |v_cp|^2 / 2
F_a   = qbar*A * [-Cd, -Cn*beta, -Cn*alpha]
tau_a = c × F_a + qbar*A*L * [Clp*omega_x, Cmq*omega_y, Cnr*omega_z] * L/(2*|v_cp|)
```

Forward flow and the declared Mach/incidence limits are enforced when the aerodynamic model is active. There is no crossflow/reverse-flight, transonic, lifting-fin, unsteady-aero or measured stability-derivative qualification.

### Frozen-mode static-stability interpretation

For zero transverse modal displacement, freeze the modal mass on the body x axis and consider small-angle, forward-flow aerodynamic static stiffness only, with positive `normal_slope`. Let `x_G=m*x0/(M+m)`. The aerodynamic lever about the frozen combined COM is `cp_x-x_G`; restoring transverse stiffness requires:

```text
cp_x < m*x0/(M+m)
```

With the slosh model disabled (m=0), this reduces to `cp_x<0`. Equality is neutral static stiffness in this reduced force model; `normal_slope=0` supplies no such stiffness. `cp_x<0` alone is not sufficient with an aft modal COM shift. This is a frozen, on-axis, small-disturbance aerodynamic condition, **not a dynamic stability guarantee** for a moving/damped oscillator, time-varying fuel mass, thrust/TVC/controller or gyroscopic coupling. Nonzero frozen transverse offsets require the full vector moment calculation.

### CP-motion damping and rate-derivative bookkeeping

`v_cp` already includes `omega × c`. Linearize about `v_O_body=[V,0,0]`, zero angular rate and small incidence, holding the reference-point velocity fixed. The normal-force lever generates rate damping even if the separately declared pitch/yaw rate derivatives are zero:

```text
Delta_tau_y = -qbar*A*Cn*cp_x^2 * omega_y/V
Delta_tau_z = -qbar*A*Cn*cp_x^2 * omega_z/V
Delta_Cmq_CP = Delta_Cnr_CP = -2*Cn*(cp_x/L)^2
```

Here `Cn=normal_slope`, `L=reference_length`; direct rate terms use nondimensional rate `omega*L/(2V)`. Treat `pitch_damping`/`yaw_damping` as the **additional residual** beyond this represented CP-motion contribution, not blindly as a measured total derivative that already includes it. If a total derivative is defined under exactly the same reference point, perturbation motion and normalization, use `Cmq_extra=Cmq_total-Delta_Cmq_CP`, and likewise for yaw.

Reference-point/motion consistency is essential: a COM-fixed rotation instead uses the CP-to-COM lever when computing its corresponding total force-induced moment derivative. A published derivative about another point, or with a different reduced-rate convention/unsteady contribution, cannot be corrected simply by subtracting this O-fixed formula. The current input restricts direct rate derivatives to [-100,0]; if a proposed residual is positive, do not silently clamp it into range or change the solver to force a match. Reconcile the derivative convention/evidence and model representability first.

### TVC command signs, scales and actuator dynamics

Let normalized controller outputs be p=`pitch`, y=`yaw`, maximum per-joint angle g=`gimbal_limit`, actual joint angles gp/gy, nozzle arm a=`nozzle_arm`, and actual thrust T. The implementation is:

```text
gp_target = p*g             gy_target = y*g
jointDot = clamp((joint_target-joint)/gimbal_tau, -gimbal_rate, +gimbal_rate)
F_T_body = T*[cos(gp)*cos(gy), -cos(gp)*sin(gy), sin(gp)]
r_nozzle/O = [-a,0,0]
tau_T_body = r_nozzle/O cross F_T_body
           = [0, a*T*sin(gp), a*T*cos(gp)*sin(gy)]
```

Thus a positive pitch command requests a positive gp, tilts thrust toward body +Z and gives a positive body-Y thrust moment. A positive yaw command requests positive gy, tilts thrust toward body -Y and gives a positive body-Z thrust moment (within the declared small joint-angle domain). By the right-hand rule, positive omega_y turns nose +X toward -Z; positive omega_z turns +X toward +Y. These are **body-axis** statements, not unconditional screen/up/north directions. There is no direct roll actuator.

The outputs request finite-lag/rate-limited joints, not instantaneous Euler attitude or angular velocity. `throttle` is [0,1], pitch/yaw are [-1,1]; out-of-range output fails unless explicitly bounded in source. At fuel depletion actual thrust is zero regardless of throttle request. Use separate small open-loop pitch/yaw pulses, preferably with aero/slosh disabled, to confirm axes and signs before closing a controller. Game input polarity still requires qualification on export.

### Bidirectional modal mechanics

Let main-body mass M and principal inertia J be about the main reference O. Additional constant modal mass m is at body position `s=[x0,eta_y,eta_z]`, with relative velocity `u=[0,etaDot_y,etaDot_z]`. Let B select the transverse axes and S be the cross-product matrix of s. The point acceleration in body coordinates is:

```text
a_point = a_O + omegaDot × s + omega × (omega × s) + 2*omega × u + B*etaDDot
bias = omega × (omega × s) + 2*omega × u
Jacobian = [I, -S, B]
```

Generalized acceleration is `[a_O_body, omegaDot, etaDDot]`. The symmetric mass matrix is:

```text
H = diag(M*I3, J, 0_2) + m * Jacobian^T * Jacobian
```

Its right-hand side is:

```text
[F_external + M*g_body,
 tau_external - omega × (J*omega),
 -k*eta - c*etaDot]
 + m * Jacobian^T * (g_body - bias)

k = m*omega_n^2
c = 2*zeta*m*omega_n
```

Solving all eight equations gives main translation, angular acceleration and modal acceleration simultaneously. Main-body reaction is `-m*(a_point - g_body)` and reaction moment is `s × reaction`. This is a genuine bidirectional coupling, not a one-way driven animation. The body coordinates of the constrained oscillator and its internal spring potential are part of the model.

This is **one non-draining, constant modal mass with an axial constraint**, not free-surface CFD, wall impact, fluid redistribution, structural bending or a calibrated liquid tank. A fixed spring frequency does not infer dependence on axial acceleration or fill level. Displacement exceeding `travel` stops the run; no impact force is fabricated.

Fuel changes only the symmetric main-body mass/inertia using an explicit balanced translational/angular efflux closure. It does not change or drain the modal mass. Arbitrary moving-COM fuel geometry, nozzle angular-flow effects and general draining-tank dynamics are not implemented.

### Fixed-base versus freely coupled modal frequency

`slosh.frequency=f` defines fixed-base spring/damper parameters `omega_n=2*pi*f`, `k=m*omega_n^2`, `c=2*zeta*m*omega_n`. It is not a promise that every trajectory oscillates at f.

For an undamped single-plane linearization about zero transverse displacement/rate, with a nonspinning body free to translate/rotate, constant M/J, no axial loading or external/controller restoring terms, elimination of the free base gives:

```text
etaDDot + (2*pi*f)^2*(1 + m/M + m*x0^2/J_perp)*eta = 0
f_coupled = f*sqrt(1 + m/M + m*x0^2/J_perp)
J_perp = J_y for eta_z; J_z for eta_y
```

J is the **main-body** principal inertia about O, excluding the modal point mass contribution already assembled in H. Spin, damping, axial loading, forced motion and varying mass/inertia change this simple interpretation. The model can change its response through mechanical coupling/loading; it does not infer real liquid modal mass/stiffness from effective axial acceleration, fill level, free-surface geometry or capillarity. A fixed-base test frequency cannot simply be transferred to a ballistic coast/free-fall regime. No free-surface/low-g/impact validation is implied.

### Integration and evidence

Adaptive Dormand–Prince 5(4) splits at controller/sample boundaries, fuel exhaustion and ground contact. Embedded fourth/fifth-order differences control the next step; rejected trials do not advance state. Absolute tolerances are 1e-7 m (reference position), 1e-8 m/s (reference velocity), 1e-9 kg (main mass), 1e-11 (quaternion components), and 1e-10 in each remaining SI state component. Error is the maximum component ratio against `atol + rtol * max(abs(old), abs(new))`, with a rotation-step limiter. `scenario.step` is a maximum, not a promise of fixed integration intervals. Tolerances constrain an estimated local error, not total physical or global integration uncertainty. The default Compatible profile permits 600,000 accepted-plus-rejected trials and 5,000,000 derivative evaluations; event bisections consume evaluation budget too. Explicit High/Expert profiles raise work, duration and retained-output ceilings; physical validity and tolerance are unchanged. Resource estimates are policy bounds, not measured heap or available RAM. Quaternion is normalized after accepted steps. An integer-indexed controller clock is snapped to its exact scheduled boundary, avoiding threshold-command changes caused by accumulated floating-point time. Output sampling can change numerical partitions, not control timestamps. Work/resolution/rotation/travel/domain guards refuse unsupported runs rather than silently extrapolate.

Total energy and momenta are diagnostics. Their conservation is checked only in the matching unforced, no-gravity/no-loss, constant-mass configurations. Thrust, mass flow, aerodynamic losses, gravity and modal damping change the applicable balances.

The independent SciPy test assembles H from the point-mass Jacobian, independently implements the controller and interpolation, and compares full state histories. This is **numerical verification using shared source data and assumptions**, not experimental calibration, flight validation or a physical uncertainty bound.

## Export into pure Vizzy

1. Keep the FlightScript source.
2. Supply an explicit JSON object mapping each used non-time sensor name to a scalar pure Vizzy expression. Units, axes and signs are the user's responsibility.
3. Generate the controller and review its manifest.
4. Save `.dsl` plus the manifest, or explicitly replace the pure Vizzy editor content.
5. The IDE parses and applies existing XML export guards before replacing anything. The previous program remains in undo and in a separate backup (`VizzyProfessionalLab.previous` and browser storage when available).

There are **no automatic zero sensor placeholders**. The open-loop example uses only relative time and can export without non-time mappings. Test-suite zero/synthetic bindings exist only to verify compiler behavior; they are not deployment recommendations.

Arithmetic, branches, sensor snapshots, clamp and the discrete PID algorithm are lowered structurally. Simulation relative time maps to `cp.tt - start_time`. Target waits cannot guarantee the same control cadence, so the complete export is always labeled `APPROXIMATE_DEPLOYMENT`, never equivalent full-model conversion. PID uses elapsed target time rather than blindly assuming the requested wait duration. Numeric/runtime-output traps from the simulator are not reproduced as target exception blocks. Sine/cosine export is refused until the target runtime angle convention is explicitly qualified.

Geometry, material properties, atmosphere, aerodynamic forces/moments, simulated slosh coordinates and structural diagnostics **do not convert into game blocks**. Non-time simulated sensors require an actual game measurement/estimator binding. There is no universal PID transfer, automatic game vehicle design import, game connection or game-runtime validation.

## Shared IDE workspace and result inspection (V8.1.1)

The professional and vacuum workspaces are ordinary DOM children of each original IDE workspace. There is no iframe, shadow tree, separate laboratory stylesheet, or copied palette. Scoped layout rules are appended to each edition's existing host stylesheet; buttons/editors use the host control classes and CSS variables. Existing host file/edit commands are routed to the active professional document. Pure Vizzy source and FlightScript remain separate languages and histories, with explicit controller-only conversion.

Visual uses its existing global language selector; Retro retains a workspace language selector. The original Retro code keyboard can edit focused professional text fields; it is hidden when opening the workspace or changing to non-source views so its old DSL target cannot obscure results. Returning to pure Vizzy restores the original workspace and prior keyboard-open state. Only the Visual block-movement overlay is suspended. The original virtual cursor is restored in V8.1.3 and can operate the shared simulation workspace; see the explicitly audited host cursor routing patch.

The professional Results view adds an equal-axis east/up trajectory, dynamic pressure, actual/requested pitch/yaw gimbal angles, and a selectable output-row inspector. CSV exports all output rows with SI column names; full JSON retains source, assumptions, controller records and reproducibility identities. This is output-row inspection, not re-integration or animated real-time control.

`acceptedStepMaxima` records height, pressure, Mach, angular speed and slosh travel at all accepted internal integration endpoints, separately from output-sampled maxima. These are **not guaranteed continuous extrema**. Positive-to-negative vertical reference velocity crossings are localized by bisection and reported as `apogee-reference` events; `apogeeReferenceM` is null when no such event occurs during the run, not an estimate of future coast apogee. Position/velocity and this event refer to the main-body reference point, not system COM.

## Minimum-device resources (V8.1.2)

Default `compat` targets 6GB total RAM devices with approximately 2–3GB available, with a conservative retained-data policy rather than consuming that full amount. It permits 120 seconds, 600,000 trials and about 12,000 output rows. Policy working / transfer-export peak ceilings are 192 / 768 MiB; browser/IDE baseline, other tabs and engine variability are additional. No automatic free-memory detection or hardware-based tier promotion is performed.

`high` allows 600 seconds, 3,000,000 trials and about 50,000 output rows, with 512 / 2048 MiB policy ceilings. `expert` allows 1800 seconds, 9,000,000 trials and about 150,000 rows, with 1792 / 7168 MiB ceilings. These require explicit UI confirmation and reset to Compatible on reload. Suggested available RAM is at least 4GB for High and 8GB for Expert; browser per-page limits may still be smaller. Caps are independent, not a promise that all can be maximized at once.

Changing a tier changes only resource permission and plotting limits. Duration, step, sample interval and rtol are changed only through explicit source edits or the Apply settings button. Resource-preflight failure does not overwrite the source. Full output rows and control records are budgeted independently of internal integration steps. There is one compute Worker; batch cases are sequential, retaining summaries and bounded event logs rather than three full trajectories. Worker progress is throttled, cancellation terminates it, and work/data/time guards fail explicitly rather than silently reducing data or declaring partial success. Long duration is not empirical validation or permission to leave the local physical domain.

Charts use bounded extrema-preserving display buckets, not every retained row; the row inspector and exported JSON/CSV keep all output samples. JSON/CSV export uses bounded chunks. CLI `run ... --out result.json --profile high` explicitly enables High; omitting the flag uses Compatible. See `MEMORY-PROFILES.md` for the complete policy and validation caveats.

### Worked 120-second Compatible/source-mode budget

The 600,000-trial budget is not just `duration/step`. The current preflight base-work estimate is:

```text
rows = ceil(T/sample) + 2
controls = ceil(T/period) + 1
baseTrials = ceil(T/step) + rows + controls + 4
```

For T=120s, sample=.01s and period=.02s, rows=12,002 and controls=6,001. Preflight requires `ceil(120/step)<=581,993`, corresponding to step at least about **0.206188ms** before any adaptive rejection/event overhead. Therefore `.2ms` fails even before actual integration. `.25ms` or `.5ms` can leave more work margin, subject to the existing actuator/modal resolution constraints, other budgets and the actual trajectory domain. This is a budget illustration, not a completion or accuracy guarantee. Sample must be at least .01s for the conservative 12,002-row preflight cap over a full 120s.

Accepted plus rejected trials, derivative work (including event roots), time limits and output/control budgets are independently checked at runtime. Not all combinations of maxima are simultaneously feasible. Refined mode uses a different effective step/work allowance; use its displayed preflight instead of applying the source-mode numerical threshold unchanged.

## Flight Simulation feedback and numerical refinement (V8.1.3)

The visible workspace is now **Flight Simulation**. Compatibility API identifiers/storage keys retain their old names; `VizzyFlightSimulation` aliases the same workspace object. The original Visual virtual cursor is restored and its host routing explicitly extended to same-document simulation selectors and sliders. This host UI patch is audited separately from untouched parser/XML/block kernels.

The Event log has combined severity/category filters, 50-row DOM pagination, JSON export, and nearest-output-row inspection with an explicit event/output time difference. Physical root events, exact control-clock transitions, accepted-step warnings/maxima and UI checkpoint observations retain distinct `timeBasis` values. Repetitive optional events are limited to64 per type and omissions are counted; key lifecycle/physical events reserve capacity. Live display buffers up to2048 records; completed engine logs retain their named-profile event budget. Neither threshold warnings nor accepted-step max-q claim continuous-root localization.

Failure attaches a bounded `error.simulation` checkpoint, not a full result. UI and exported logs mark failure/stop as `complete:false`; manual stop uses the last reported checkpoint (possibly no simulation time), not an invented exact termination time. The completed result carries explicit `complete:true`, `diagnostics`, event counts, suppression counts and conservation applicability. Energy/momentum drift only diagnoses conservation in the explicitly closed, unforced, constant-mass, zero-gravity/zero-damping case.

The independent **Numerical mode** selector defaults to `source`. Explicitly confirmed `refined` keeps the same memory profile, retained-output/event/plot ceilings, sample/control clocks and source text. Effective maximum step is source step/4; effective rtol is `min(source rtol,1e-11)`; each absolute tolerance is scaled by .01. Trial/evaluation work budgets multiply by8, and wall-time by10 with a2-hour ceiling (Compatible30minutes). Source settings remain in `config`; effective settings are recorded in `resources.numerics`, `summary.numerics`, the initial numerical-settings event and execution provenance. Refresh resets this mode. Reproduce using both recorded `resources.profile` and `resources.quality`.

This trades CPU/time for stricter estimated numerical error without retaining every internal step. It is not a physical-model upgrade, CFD, a guarantee of100-fold total error improvement or proof of empirical accuracy. Physical guards still apply and resource caps can still reject a difficult job. See `FLIGHT-SIMULATION-UPDATE.md` for workflow and testing limitations.

## Headless development

In the companion `pro-lab` source directory, Node.js 18+ is sufficient for runtime:

```sh
node cli.cjs check examples/01-coupled-ascent.flight
node cli.cjs run examples/01-coupled-ascent.flight --out results/ascent.json
node cli.cjs batch examples results/batch
node cli.cjs lower design.flight bindings.json controller.dsl
node tests/model.cjs
```

Independent numerical tests require NumPy/SciPy: `OPENBLAS_NUM_THREADS=1 python3 tests/independent.py`. Browser checks require Playwright/Chromium and a server at port 8784 serving the V8.1 site: `node tests/browser.cjs` and `node tests/shared-ui.cjs`, `node tests/resources.cjs` `node tests/resource-browser.cjs`, `node tests/flight-feedback.cjs` and `node tests/flight-ui.cjs`.

`build.py` assembles the shared workspaces into both IDE editions and creates the site plus two offline single-file IDEs. Old direct laboratory URLs redirect to the integrated workspace. It requires the retained `../release-v8.0/site` baseline. It does not edit any baseline asset. Historical V7.x builder scripts are not current build entry points.

## Sources and rights

- NIST Cryogenic Material Properties, 6061-T6 Aluminum (UNS A96061): https://trc.nist.gov/cryogenics/materials/6061%20Aluminum/6061_T6Aluminum_rev.htm . Original HTML, SHA256 and per-property domains are retained. Fit residual percentages are not total uncertainty, statistical sigmas or strength allowables. https://trc.nist.gov/cryogenics/materials/references.htm documents the underlying literature.
- NOAA/NCEI IGRA2.2 historical sounding: https://www.ncei.noaa.gov/products/weather-balloon/integrated-global-radiosonde-archive . Station USM00072694, nominal 2026-01-01 00 UTC. Original sounding, derived CSV and audit are retained in the development source data directory.
- The reviewed Basic Finner article and Zenodo pressure record are **not** sources of fitted aerodynamic or slosh coefficients in this model. Their earlier availability does not qualify this model physically.
- Project code is MIT. Original agency data and underlying publications retain their own terms. No agency endorsement is claimed.
