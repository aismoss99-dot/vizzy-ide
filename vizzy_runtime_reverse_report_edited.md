# 《Juno: New Origins》（SimpleRockets 2）Vizzy 可视化航电虚拟机（VM）运行逻辑逆向工程报告

> **逆向基准版本**：Android ARMv7-A（32-bit Thumb-2 / ARM32 +
> VFPv3-D32）`libil2cpp.so`（57,255,344
> 字节，`PH[1]: vaddr == file_offset`）+ Il2CppDumper
> 符号表（`dump1.txt` / `dump2.txt`，共 13,542 个 C# 类型）+
> `global-metadata.dat`（v31，23,781 个字符串字面量）+ 实船样本
> `n5.xml`（`xmlVersion="15"`，148 部件）。\
> **配套姊妹文档**： 1.
> 物理引擎、质量/质心/造价公式逆向：`/home/user/work/juno_physics_reverse_report.md`
> 2. `Craft.xml` 语法与全量 56
> 个部件修饰器（PartModifier）字典：`/home/user/work/craft_xml_reference_manual.md`

------------------------------------------------------------------------

## 目录

1.  [逆向总览与 Vizzy
    虚拟机（VM）四层体系结构](#1-逆向总览与-vizzy-虚拟机vm四层体系结构)
2.  [宿主生命周期、帧级更新、指令配额与电力消耗模型（含引擎广播耗电失效
    Bug
    实证）](#2-宿主生命周期帧级更新指令配额与电力消耗模型含引擎广播耗电失效-bug-实证)
3.  [协程多线程调度器（`Process` /
    `Thread`）与指令时间片轮转算法](#3-协程多线程调度器process--thread与指令时间片轮转算法)
4.  [调用栈帧（`StackFrame`）、动态作用域（Dynamic Scoping）与运行态 XML
    持久化（`<Process>`）](#4-调用栈帧stackframe动态作用域dynamic-scoping与运行态-xml-持久化process)
5.  [动态类型系统（`ExpressionResult`）、5×5 隐式转换矩阵与 `_result`
    引用别名机制](#5-动态类型系统expressionresult55-隐式转换矩阵与-_result-引用别名机制)
6.  [全量 27 条指令与 18
    类表达式的底层执行语义精解](#6-全量-27-条指令与-18-类表达式的底层执行语义精解)
7.  [事件分发器（`ProgramEventHandler`）、消息广播路由与并发重入机制](#7-事件分发器programeventhandler消息广播路由与并发重入机制)
8.  [飞控自动驾驶、PCI/局部/地理坐标系转换与 Funk / `InputController`
    变量双向桥接](#8-飞控自动驾驶pci局部地理坐标系转换与-funk--inputcontroller-变量双向桥接)
9.  [实船样本 `n5.xml`
    航电走查与高频制导脚本性能优化/避坑指南](#9-实船样本-n5xml-航电走查与高频制导脚本性能优化避坑指南)

------------------------------------------------------------------------

## 1. 逆向总览与 Vizzy 虚拟机（VM）四层体系结构

### 1.1 二进制模块分布与挂载机制

在 `libil2cpp.so` 中，Vizzy 航电系统共由 **143 个 C#
类型**构成，横跨三个核心命名空间：

  -----------------------------------------------------------------
  层级 命名空间 TypeDefIndex 范围 职责定位 ----------------------
  -----------------------------------------------------------------

  ---------------------------------------------------------------------------------------------------------------
  **编辑器 UI 层** `Assets.Scripts.Vizzy.UI.*` `TD 40 .. 91`
  积木拖拽、连接点吸附（`MaxConnectionDistance = 50`）、`NodeFormat` 槽位解析与撤销栈

  **宿主部件修饰器层** `Assets.Scripts.Craft.Parts.Modifiers` `TD 2206 .. 2209` `FlightProgramData` /
  `FlightProgramScript`：将 Vizzy 挂载到指令舱/探测器，接管帧循环、电池扣电、跨船广播与存档持久化

  **飞控服务桥接层** `Assets.Scripts.Vizzy.Craft` `TD 92 .. 104` `CraftService`（实现
  `ICraftService`）：封装轨道/大气/姿态读取、坐标系变换、MFD 绘图、Funk 编译器及 `InputController` 变量导出

  **虚拟机内核与 AST `ModApi.Craft.Program.*` `TD 6886 .. 6997` 纯 C# AST 层**
  解释型协程虚拟机：`FlightProgram`、`Process`、`Thread`、`ThreadContext`、`StackFrame`、`ExpressionResult`、27
  条 `ProgramInstruction` 与 18 类 `ProgramExpression`
  ---------------------------------------------------------------------------------------------------------------

> **为什么官方 17 个内置 `PartType` XML 原型中均不含
> `<FlightProgram>`？**\
> 对内置部件原型库（`CommandPod1.xml`、`CommandDisc1.xml`、`CommandChip1.xml`
> 等）的全量扫描与 `FlightProgramData.Create(PartData part)`（RVA
> `0x2833ACC`）反汇编证实：**`<FlightProgram>`
> 并非静态写在部件原型表里，而是在建造器（Designer）中勾选/添加 Flight
> Program 时，由 `PartData.AddModifierData<FlightProgramData>()`
> 动态注入到具体载具 XML 的 `<Part>` 子节点下**。

### 1.2 四层运行时架构总图

    +——————————————————————————-----+
    |                      Unity 主线程渲染帧循环 (FlightSceneScript)                     |
    |   注意：FlightProgramScript 实现 IFlightUpdate 而非 IFlightFixedUpdate！             |
    |   因此 Vizzy 运行在渲染帧 Update() 频率下，而非 50 Hz 刚体物理 FixedUpdate() 频率！   |
    +————————————-----+————————————-----+
                                              | FlightUpdate(in FlightFrameData frame)
                                              v
    +——————————————————————————-----+
    | 1. 宿主修饰器层: FlightProgramData (TD 2206) / FlightProgramScript (TD 2209)        |
    |    - 时间倍率门控 (WarpMode > 1 时挂起)     - 电池电量门控 (_battery.IsEmpty 检测)   |
    |    - 每帧配额注入 (_maxInstructions = 25)   - 电力结算与 RemoveFuel 扣电            |
    |    - 存档状态序列化 (<Process> / <Variables>) - 跨部件/跨载具消息路由               |
    +——————--+————————————-----+——————--+
                         |                                         |
                         v                                         v
    +————————————----+   +————————————--+
    | 2. 事件与飞控桥接层                     |   | 3. VM 协程进程内核: Process (TD 6908) |
    |  - ProgramEventHandler (TD 6913)       |   |  - 全局变量表: VariableSet            |
    |    6 类事件监听 -> CreateThread         |   |  - 新线程缓冲队列: _newThreadContexts |
    |  - CraftService (TD 103)               |   |  - 活跃协程池: _threads (上限 50)     |
    |    CraftProperties (220+ 属性委托)     |   |  - 轮转游标: _startThreadIndex        |
    |    PCI <-> Local <-> LatLong 坐标变换  |   +——————+——————-+
    |    Funk <-> Vizzy 全局变量双向解析Token |                      | Round-Robin 单步
    +————————————----+                      v
                                                 +————————————--+
                                                 | 4. 协程执行体: Thread (TD 6923)       |
                                                 |  - _currentInstruction (指令指针 IP)  |
                                                 |  - ThreadContext -> StackFrame 栈     |
                                                 |    (上限 100 层; 含局部变量与循环状态) |
                                                 |  - AST 节点求值:                      |
                                                 |    27 种 ProgramInstruction.Execute   |
                                                 |    18 种 ProgramExpression.Evaluate   |
                                                 |    动态联合体 ExpressionResult (0x4C) |
                                                 +————————————--+

------------------------------------------------------------------------

## 2. 宿主生命周期、帧级更新、指令配额与电力消耗模型（含引擎广播耗电失效 Bug 实证）

### 2.1 虚拟机硬编码配额常量表

反汇编 `FlightProgramData..ctor`（RVA
`0x2833F04`）得到引擎出厂硬编码常量，以及实船 `n5.xml`（Part `id="5"`
`CommandDisc1`）中的 XML 属性覆盖关系如下：

  ------------------------------------------------------------------------
  C# 字段名 偏移 XML 属性名 构造函数默认值 `n5.xml` 样本值 物理/运行含义
  ------------------------------------------------------------------------

## ------------------------------------ ----------------

  --------------------------------------------------------------------------
  `_maxInstructionsPerFrame` `待核验（本报告原记 +0x60）`
  `maxInstructionsPerFrame` **`25`** `25`（默认缺省） **单个 `FlightProgram`
  (`0x19`) 每渲染帧最多执行的指令总数**（所有活跃线程共享！）

  `_maxThreads` `待核验（本报告原记 +0x64）` `maxThreads` **`50`**
  `50`（默认缺省） 单个 `FlightProgram`
  允许共存的最大活跃线程数与待启动队列上限 (`0x32`)

  `_maxCallStackSize` `待核验（本报告原记 +0x5C）` `maxCallStackSize`
  **`100`** `100`（默认缺省） **单个线程的最大 `StackFrame` (`0x64`)
  深度**（`if`、`while`/`for`/`repeat`、自定义指令/表达式共用！）

  `_powerConsumptionPerInstruction` `待核验（本报告原记 +0x68）`
  `powerConsumptionPerInstruction` `0.0f` **`0.01`** 每执行 1
  条指令对应的基准功率系数（见 2.4 节精确公式）

  `_broadcastPowerConsumptionPerByte` `待核验（本报告原记 +0x58）`
  `broadcastPowerConsumptionPerByte` `0.0f` **`0.1`** 向 `AllCrafts`
  广播时按字符串长度计算的附加功率系数（实际计数单位待核验）（**因底层覆写
  Bug 实际未生效**，见 2.5 节）

  `_saveFlightProgram` `待核验（本报告原记 +0x84）` `saveFlightProgram`
  **`true`** (`1`) `true`（默认缺省） 快速存档/切船时是否将 `<Program>`
  与运行态 `<Process>` 写入状态 XML
  --------------------------------------------------------------------------

### 2.2 启动与热恢复管线（`FlightStart` vs `RestoreFromState`）

当载具进入飞行场景时，`FlightProgramScript.FlightStart()`（RVA
`0x2835FD8`）在绑定指令舱电源（`_battery = CommandPod.BatteryFuelSource`）后调用
`StartProgram()`（RVA `0x2836060`），存在两条截然不同的分支：

1.  **全新发射分支（`Data.SerializedProcess == null`）**：
    -   调用 `CreateProcess()`（`0x28384FC`）解析 `<Program>` AST，并将
        AST 中定义的全局变量初始值克隆进 `Process.Variables`。
    -   调用 `InitializeEvents()`（`0x2837520`）向 `CraftScript`
        注册碰撞、爆炸、对接、SOI 切换事件钩子。
    -   调用
        `_eventHandler.OnFlightStart()`（`0x28360D8`）：遍历程序中所有
        `<Event event="FlightStart">`
        积木块（支持多个并存！），为每个块调用 `Process.CreateThread`
        压入 `_newThreadContexts` 待启动队列。
2.  **读档/切船恢复分支（`Data.SerializedProcess != null`）**：
    -   调用
        `Process.Deserialize(Data.SerializedProcess)`（`0x1BB3874`），直接根据节点
        `id` 恢复所有挂起中的线程指令指针 `_currentInstruction`、整条
        `CallStack` 栈帧、局部变量值以及 `WaitSeconds` / `For` /
        `Repeat` 的 `NodeStates` 浮点进度。
    -   **不再触发
        `OnFlightStart()`**，保证程序从存档冻结的那一条指令精确续跑，不会重复执行起飞初始化逻辑。

### 2.3 渲染帧调度入口：`FlightProgramScript.FlightUpdate` 精确伪代码

本报告将
`FlightProgramScript.FlightUpdate(in FlightFrameData frame)`（RVA
`0x28360F8 .. 0x2836538`）识别为调度入口；由于配套手册曾记录不同接口，
接口归属和实际调用频率仍需通过目标版本的接口表及调用链复核。以下伪代码只描述
该 RVA 对应方法体中记录的门控逻辑：

``` csharp
// RVA: 0x28360F8 (本报告识别为 IFlightUpdate；接口归属待核验)
public void FlightUpdate(in FlightFrameData frame)
{
    this._powerConsumption = 0f; // [0x2836110] 每帧开头强制清零瞬时功率显示值

    if (this._process == null)
        return;

    // 无论是否断电、是否快进，TimeSinceLaunch 始终按世界物理流逝时间累加
    this._craftService.TimeSinceLaunch += frame.DeltaTimeWorld;      // [0x2836154]
    this._craftService.Update(frame.DeltaTimeWorld, Time.unscaledDeltaTime);

    // 门控 1：非物理时间加速（On-Rails Time Warp, WarpMode > 1）期间完全挂起 VM
    // 注：实时 (0) 与物理时间加速 Physics Warp (1, 如 2x/4x) 正常放行
    if ((int)this._flightScene.TimeManager.CurrentMode.WarpMode > 1) // [0x283625C]
        return;

    // 门控 2：电力检查（仅当 powerConsumptionPerInstruction != 0 时生效）
    if (this._powerConsumptionPerInstruction != 0f)                  // [0x2836270]
    {
        if (this._battery == null || this._battery.IsEmpty)          // [0x28362B4]
        {
            // 断电时跳过 _process.Update()：所有线程、局部变量、WaitSeconds 计时器原地冻结！
            // 每隔 20 秒（unscaledTime）在屏幕弹出持续 5 秒的断电警告
            if (Time.unscaledTime - this._lastPowerMessage > 20f)    // [0x2836350]
            {
                this._flightScene.FlightSceneUI.ShowMessage("...", false, 5f);
                this._lastPowerMessage = Time.unscaledTime;
            }
            return;
        }
    }

    // 执行本帧 VM 协程时间片轮转（传入世界物理帧长 DeltaTimeWorld 与上限 25 条指令）
    int executed = this._process.Update(frame.DeltaTimeWorld, Data.MaxInstructionsPerFrame); // [0x2836448]

    if (this._powerConsumptionPerInstruction != 0f)
    {
        // 计算游戏内部功耗数值；物理单位尚未由当前证据确认。此处直接覆写 _powerConsumption。
        this._powerConsumption = (float)executed * this._powerConsumptionPerInstruction * 0.001f; // [0x2836480]

        // 从指令舱绑定的电池组扣除本帧资源量；Battery 内部物理单位尚待确认。
        double fuelToRemove = (double)(this._powerConsumption * Time.deltaTime); // [0x28364A0..0x28364B0]
        this._battery.RemoveFuel(fuelToRemove);                                  // [0x2836514]
    }
}
```

### 2.4 电力消耗计算路径与时间倍率耦合（物理单位待核验）

当前汇编记录显示，指令执行数量、`powerConsumptionPerInstruction` 系数和
`Time.deltaTime` 共同参与本帧扣电计算。可确认的是代码路径中的数值关系；
**仅凭现有材料，尚不能把内部数值直接换算为 kW、kJ 或 Wh**。`n5.xml` 中
`FuelTank amount="180000"` 的资源单位也未由此处的汇编片段证明。

按报告记录的计算路径，可暂写为：

$$P_{\text{internal}} = N_{\text{exec}} \cdot c_{\text{inst}} \cdot 10^{-3}$$
$$\Delta Q_{\text{internal}} = P_{\text{internal}} \cdot \Delta t_{\text{Unity}}$$

其中 `P_internal` 和 `Q_internal` 仅表示游戏内部计算量，不赋予 SI
物理单位。 若 `n5.xml` 的
`powerConsumptionPerInstruction = 0.01`，且每帧执行 25 条指令，
则每秒累计扣减量可按目标帧时长求和；在帧率稳定、每帧始终满载的理想条件下，
`N_exec` 与帧数的乘积会随 FPS 增长，而每帧 `Time.deltaTime` 相应缩短，
因此**不能从这条公式推出"高刷新率必然耗电翻倍"**。

原文关于 Physics Warp 的讨论也应区分 `frame.DeltaTimeWorld` 与
`Time.deltaTime`：前者传入
`Process.Update`，后者参与扣电。二者在不同时间倍率
模式下的具体关系，需要结合 Unity `timeScale`
和目标版本时间管理器实现验证； 本节不将"省电效应"写成无条件结论。

### 2.5 【重大逆向发现 #1】跨载具广播附加耗电（`broadcastPowerConsumptionPerByte`）的覆写问题

对比 `FlightProgramScript.BroadcastMessage`（RVA `0x2834730`）与
`FlightUpdate`（RVA `0x2836480`）的 ARM32
机器码，我们发现了一个**有明确机器码依据的的原版代码级 Bug**：

1.  当某线程在 `_process.Update(...)` 内部执行
    `broadcast [msg] with data [data] to craft`（`BroadcastScope.AllCrafts = 2`）时，`BroadcastMessage`
    在 `0x2834764 .. 0x28347CC` 执行了精确的字节数功率累加：

    ``` arm
    ; FlightProgramScript.BroadcastMessage @ 0x2834790..0x28347CC
    0x2834790: ldr      r7, [r5, #8]          ; r7 = messageName.Length (UTF-16 字符数)
    0x2834798: bl       #0x1baedd4            ; data.get_TextValue()
    0x28347a8: ldr      r0, [r0, #8]          ; r0 = data.TextValue.Length
    0x28347ac: vldr     s0, [r4, #0x4c]       ; s0 = _broadcastPowerConsumptionPerByte (0.1f)
    0x28347b4: add      r0, r0, r7            ; r0 = msgLen + dataLen
    0x28347bc: vcvt.f32.s32 s2, s2            ; s2 = (float)(msgLen + dataLen)
    0x28347c0: vmul.f32 s0, s2, s0            ; s0 = totalChars * 0.1f
    0x28347c4: vldr     s2, [r4, #0x5c]       ; s2 = this._powerConsumption
    0x28347c8: vmla.f32 s2, s0, s4            ; s2 += s0 * 0.001f
    0x28347cc: vstr     s2, [r4, #0x5c]       ; 写回 this._powerConsumption!
    ```

2.  **然而！** `BroadcastMessage` 运行在 `0x2836448: bl Process.Update`
    的调用栈内部。几微秒后，`Process.Update` 返回到
    `FlightUpdate`，紧接着执行 `0x2836460 .. 0x2836480`：

    ``` arm
    ; FlightProgramScript.FlightUpdate @ 0x2836460..0x2836480
    0x2836460: vmov         s2, r0            ; r0 = executed 指令条数
    0x2836468: vcvt.f32.s32 s2, s2
    0x283646c: vmul.f32     s0, s2, s0        ; s0 = executed * _powerConsumptionPerInstruction
    0x283647c: vmul.f32     s0, s0, s2        ; s0 *= 0.001f
    0x2836480: vstr         s0, [r4, #0x5c]   ; <-- 直接用 vstr 覆写了 [r4, #0x5c]，而非 vadd.f32！
    ```

3.  **逆向结论**：程序员在 `BroadcastMessage`
    中实现了按字符数计费的广播电耗累加到 `_powerConsumption`，却在
    `FlightUpdate` 结算时误写了 `=` 而非 `+=`（且若
    `_powerConsumptionPerInstruction == 0f` 则连 `RemoveFuel`
    分支都不会进入）。因此**在当前版本引擎中，`broadcastPowerConsumptionPerByte="0.1"`
    未生效------哪怕单帧向全太阳系广播 长度为 100 KB
    编码文本，额外广播电耗也为 `0`**！

------------------------------------------------------------------------

## 3. 协程多线程调度器（`Process` / `Thread`）与指令时间片轮转算法

Vizzy 并不使用 OS 线程或 C# `IEnumerator` 协程，而是在
`ModApi.Craft.Program.Process`（TD
`6908`）中手写了一套基于指令指针（IP）和显式栈的**确定性协作式多任务虚拟机**。

### 3.1 双级线程队列与 50 线程硬上限

`Process` 维护两个容量上限均为 `_maxThreads = 50` 的列表： 1.
**`_newThreadContexts`（`List<ThreadContext>`，偏移
`+0x14`）**：待启动缓冲池。 - 在 `FlightStart`
或任意运行期事件（碰撞、收到广播消息等）触发时，`Process.CreateThread(ProgramInstruction entry)`（RVA
`0x1BB3600`）先检查
`_newThreadContexts.Count < _maxThreads`（50）。若已达 50，返回
`null`，`ProgramEventHandler.CreateThread`（`0x1BB6814`）打印警告并**直接丢弃该事件**。 -
说明：**同帧内由 `BroadcastMessageInstruction` 触发的新线程只进入
`_newThreadContexts`，绝不会在当前 `Process.Update`
帧立即抢占执行，必须等到下一渲染帧开头才会被激活**！ 2.
**`_threads`（`List<Thread>`，偏移 `+0x20`）**：活跃运行池。 - 每次
`Process.Update` 开头调用 `StartNewThreads()`（RVA `0x1BB5840`）：当
`_newThreadContexts.Count > 0 && _threads.Count < 50`
时，逐个取出队首（`RemoveAt(0)`，FIFO 顺序）封装为 `new Thread(ctx)`
追加到 `_threads` 末尾。若活跃线程已满 50 个，多余的新线程会滞留在
`_newThreadContexts` 中排队，直到有旧线程结束腾出槽位。

### 3.2 共享 25 指令配额的 Round-Robin 轮转算法（`Process.Update`）

反汇编 `Process.Update(double deltaTime, int maxInstructions)`（RVA
`0x1BB58B4 .. 0x1BB5C08`）还原其精确调度算法：

``` csharp
// RVA: 0x1BB58B4
public int Update(double deltaTime, int maxInstructions) // maxInstructions = 25
{
    this.DeltaTime = deltaTime;
    this.StartNewThreads(); // 将 _newThreadContexts 晋升入 _threads（上限 50）

    if (this._threads.Count == 0)
        return 0;

    int startIdx = this._startThreadIndex % this._threads.Count; // [0x1BB599C] 上帧保存的公平轮转起点
    int curIdx = startIdx;
    int remaining = maxInstructions; // 初始 = 25
    bool wrappedAround = false;

    while (this._threads.Count > 0 && remaining > 0)
    {
        if (curIdx == startIdx)
        {
            if (wrappedAround)
                break; // 所有活跃线程在本帧都已经跑过一轮（均处于 Wait 挂起态），提前结束本帧！
            wrappedAround = true;
        }

        Thread thread = this._threads[curIdx];
        thread.Context.DeltaTime = deltaTime; // [0x1BB5A04] 关键：仅在轮转访问到该线程时才更新其 DeltaTime！

        ThreadStepResult status = ThreadStepResult.Continue;
        while (status == ThreadStepResult.Continue && remaining > 0)
        {
            status = thread.Step(out int executedCount); // executedCount 为 0（注释）或 1（普通指令）
            remaining -= executedCount;
        }

        if (status == ThreadStepResult.Complete) // 线程自然跑完或抛出异常崩溃
        {
            this._threads.RemoveAt(curIdx);
            if (curIdx < startIdx)
                startIdx--; // 修正起点索引防止漏调或越界
            if (this._threads.Count > 0)
                curIdx %= this._threads.Count;
            wrappedAround = false;
        }
        else // status == Wait (遇到 wait 指令主动让出) 或 remaining == 0 (配额耗尽被强行抢占)
        {
            curIdx = (curIdx + 1) % this._threads.Count;
        }
    }

    // [0x1BB5BF0] 记录下一帧优先调度的线程下标，防止排在前面的死循环饿死后面的线程！
    this._startThreadIndex = curIdx;
    return maxInstructions - remaining; // 返回本帧全进程实际消耗的指令总数 [0..25]
}
```

### 3.3 【重大逆向发现 #2】高负载死循环导致的 `WaitSeconds` 计时器"时间膨胀"效应

仔细观察上方 `[0x1BB5A04]`
与轮转循环交互，会推导出一个在实战制导脚本中极易踩中的深层机制： 1. **25
条指令预算是整个 `FlightProgram` 所有线程共享的总盘子，而非每线程 25
条**。 2. 假设线程 $T_0$ 是一个**不带 `wait`
的纯计算死循环**（`while (true) { set x to x + 1 }`），而线程 $T_1$ 执行
`wait 1 seconds`。 - **第 1
帧**（$\Delta t_1 = 0.016\text{ s}$）：游标从 $T_0$ 开始，$T_0$
一口气吃光全部 25 条指令配额（`remaining == 0`），循环立刻退出，保存
`_startThreadIndex = 1`；**本帧 $T_1$ 根本没被访问到！** - **第 2
帧**（$\Delta t_2 = 0.016\text{ s}$）：游标从
`_startThreadIndex = 1`（即 $T_1$）开始！给 $T_1$ 赋
`Context.DeltaTime = 0.016`，执行 `WaitSecondsInstruction`（消耗 1
条配额，计时器仅累加了第 2 帧的 `0.016s`，**第 1 帧流逝的 `0.016s`
永远丢失了！**），随后 $T_1$ 返回 `Wait`，剩下的 24 条配额又被 $T_0$
吃光，游标停在 `_startThreadIndex = 1` 还是 `0`？看代码：当 $T_0$ 在
`curIdx = 0` 把剩下的 24 条配额耗尽时，`status == Continue`（非
`Complete`），仍会执行 `else { curIdx = (0 + 1) % 2 = 1; }`！ - 若存在
**$K$ 个不带 `wait` 的计算密集型线程**同时抢占配额，则 `WaitSeconds`
线程每 $K$ 帧才会被轮转到 1 次，其内部累加器漏掉了 $(K-1)/K$
的真实物理时间，导致 **`wait 1 seconds` 实际耗时膨胀为约 $K$ 秒**！ -
**推论**：在任何后台监控 `while (true)` 循环末尾，哪怕写一句
`wait 0 seconds` 主动交出控制权（消耗 1 条指令返回
`Wait`），也能让同帧剩余的 24
条指令立刻让渡给其他协程，减轻计时器时间膨胀。

### 3.4 单步执行机（`Thread.ProcessNext`）与单线程异常隔离

反汇编 `Thread.ProcessNext(out int executedInstructions)`（RVA
`0x1BB5C10 .. 0x1BB6140`）揭示了指令推进、块尾自动弹栈与异常隔离的底层细节：

1.  **指令计费规则（`0x1BB5F3C`）**：
    -   执行前比较
        `_currentInstruction.Style == "comment"`（`CommentInstruction`）：**注释块计费为
        `0` 条指令**（按本报告记录的 `Thread.ProcessNext`
        特殊分支；应以目标版本 完整控制流复核为准）。
    -   **其余全部 26 种 `ProgramInstruction` 每次调用
        `Execute(context)` 均严格计费 `1` 条指令**------包括处于等待中的
        `WaitSeconds` / `WaitUntil` 每帧轮询一次也消耗 `1` 条指令配额！
2.  **块尾零开销自动弹栈（`0x1BB5DF4 .. 0x1BB5F18`）**：
    -   当某分支（如 `If` 块体、`While` 循环体或 `CustomInstruction`
        函数体）执行完最后一条子指令，其 `.Next` 返回 `null`
        时，`ProcessNext` 进入紧凑
        `while (_currentInstruction == null && CallStack.Count > 0)`
        循环：连续调用 `PopStackFrame()` 并将栈帧保存的
        `ReturnInstruction` 赋给 `_currentInstruction`。
    -   **弹栈动作本身消耗 `0` 条指令配额**！例如跳出 10 层嵌套 `if`
        块到达后续语句，在同一单步末尾瞬间完成。若栈已弹空仍为
        `null`，返回 `ThreadStepResult.Complete (2)` 销毁线程。
3.  **线程级崩溃隔离（`0x1BB5FB0 .. 0x1BB612C`）**：
    -   `Execute(context)` 被包裹在 `try / catch (Exception ex)`
        中。一旦发生栈溢出（超过 100
        层）、未定义自定义指令/变量访问等异常，捕获器记录故障指令节点与
        `ErrorMessage`，向飞行日志输出错误，并返回
        `ThreadStepResult.Complete (2)` **仅终止当前崩溃线程**，同一
        `Process` 下的其他并发事件线程不受影响继续运行。

------------------------------------------------------------------------

## 4. 调用栈帧（`StackFrame`）、动态作用域（Dynamic Scoping）与运行态 XML 持久化（`<Process>`）

### 4.1 统一栈帧结构（`StackFrame`，TD `6922`）

Vizzy 没有区分"函数调用栈"和"块级控制流栈"，而是用统一的 `StackFrame`
对象承载一切嵌套结构：

  ----------------------------------------------------
  偏移 字段签名 用途说明 ---------------------------
  ----------------------------------------------------

  --------------------------------------------------------------------------------------------------
  `+0x08` `Dictionary<ProgramNode, double> _nodeStates` 存储当前栈帧内各 AST
  节点的运行期双精度状态（`For` 循环当前值、`Repeat` 已迭代次数、`WaitSeconds`
  已等待秒数、`UserInput` 状态）

  `+0x10` `ProgramInstruction <ReturnInstruction>` 当前块执行到 `.Next == null`
  时自动跳转回的目标指令指针

  `+0x14` `VariableSet <Variables>`
  当前栈帧的局部变量字典（仅在事件根帧、自定义指令帧、自定义表达式帧或首次写入局部变量时按需使用）
  --------------------------------------------------------------------------------------------------

**共用 `MaxCallStackSize = 100`
上限的四大压栈源**（`ThreadContext.PushStackFrame` @ `0x1BC13A0`）：

  -----------------------------------------------------
  压栈源 AST 节点 压入的 `ReturnInstruction` 弹栈时机
  -----------------------------------------------------

## ---------------------------------

**线程入口根栈帧**（`ThreadContext..ctor`） `null` 线程执行完毕退出时

**`IfInstruction` / `ElseIfInstruction`** 整条 `If-ElseIf-Else` 链之后的
分支子块执行到末尾（`.Next == null`）时自动弹栈跳出整条分支链
`this.Next`

**`While` / `Repeat` / `ForInstruction`** **`this`（循环头指令自身！）**
循环体跑完一轮（`.Next == null`）自动弹栈回到循环头重新判定条件；因此循环稳态运行时只占
**1 层**栈深，不会随迭代次数增长！

**`CallCustomInstruction`** `this.Next`（调用点下一条指令）
自定义指令体跑完末尾自动弹栈回到调用点下一条指令

**`CallCustomExpression`** `null` **在同一条表达式求值内部同步
`PushStackFrame(null)` -\> `Evaluate` -\> `PopStackFrame()`**
-------------------------------------------------------------------------------------------------------------------------------------------------------------------------

> **工程推论**：因为 `If` 和 `Loop` 也压 `CallStack`，若你在 5 层嵌套
> `while`/`if` 内递归调用自定义表达式，实际可用递归深度为
> $100 - 1(\text{根帧}) - 5(\text{控制流帧}) = 94$ 层；一旦
> `CallStack.Count >= 100`（`0x1BC144C`），立即抛出
> `ProgramException("Call stack size exceeded...")` 终止当前线程。

### 4.2 【重大逆向发现 #3】Vizzy 局部变量采用"动态作用域（Dynamic Scoping）"而非词法作用域！

绝大多数现代语言（C/Python/Lua/JS）均采用词法作用域（函数只能访问自身局部变量与全局变量，绝不可能读写调用者的局部变量）。然而反汇编
`ThreadContext.GetLocalVariable(string name)`（RVA
`0x1BC16F0 .. 0x1BC17A0`）揭示了截然不同的实现：

``` csharp
// RVA: 0x1BC16F0 — 逆向还原自 ARM32 机器码
public Variable GetLocalVariable(string name)
{
    // 从当前栈顶 (Count - 1) 一直向下遍历到栈底根帧 (i = 0)！
    for (int i = this._callStack.Count - 1; i >= 0; i--) // [0x1BC1708..0x1BC1770]
    {
        Variable v = this._callStack[i].Variables.GetVariable(name);
        if (v != null)
            return v; // 一旦在任意外层调用者栈帧中找到同名局部变量，直接返回！
    }
    return null;
}
```

结合 `SetVariableInstruction.Execute`（RVA `0x1BCCB74`）与
`VariableExpression.Evaluate`（RVA `0x1BB1F20`）： -
当一个节点勾选为局部变量（`_local = true`）时： -
**读取（`VariableExpression`）**：调用
`context.GetLocalVariable(name)`；若整条调用栈都没有，返回空的默认值（数值为
`0`）。 - **赋值（`SetVariableInstruction`）**：先调
`context.GetLocalVariable(name)`
沿整条调用栈向上查找；**若外层调用者栈帧中已存在同名局部变量
`x`，它会直接修改外层调用者的 `x`！** 只有当整条调用栈都不存在 `x`
时，才会在当前栈顶帧新建局部变量 `x`（`CreateLocalVariable`）。 -
**实战影响（双刃剑）**： 1. **隐式上下文透传**：在 `ReceiveMessage`
事件块（根帧自动注入局部变量 `data`）内部调用一个自定义指令
`ParsePacket` 时，即使不把 `data` 作为参数传给
`ParsePacket`，`ParsePacket` 内部直接读取局部变量 `data`
**也能直接读到外层事件收到的消息载荷**！ 2.
**调用栈变量污染隐患**：若主调函数用了局部循环变量
`local i`，被调自定义指令内部也用了未声明在参数表里的
`local i`，**被调函数会直接篡改主调函数的循环变量
`i`**！（注：若名字已在自定义指令的形式参数列表中声明，调用入口
`0x1BC2CA8` 会在新栈顶帧强制
`CreateLocalVariable`，从而正常遮蔽外层同名变量；且 `For`
循环每轮回到循环头时会从当前帧 `NodeStates[this]`
强制覆写恢复循环变量）。 -
**附：计算型变量名的动态全局反射特性（`0x1BCCC20 .. 0x1BCCD08`）**：\
在 `SetVariableInstruction.Execute` 中，如果左值槽位放入的不是
`VariableExpression` 积木，而是任意字符串表达式（例如
`join "stage_dv_" [stageIndex]`），引擎会动态计算该字符串并在
**`Process.Variables`（全局变量表）**
中按名字查找或自动创建该全局变量并赋值！这相当于原生的动态字典/哈希表能力。

### 4.3 `CallCustomInstruction` 与 `CallCustomExpression` 的求值顺序与零配额加速机制

对比 `CallCustomInstruction.Execute`（RVA `0x1BC2830 .. 0x1BC2D60`）与
`CallCustomExpression.Evaluate`（RVA `0x1BCEB8C .. 0x1BCF150`）：

1.  **严格先求参、后压栈（防止递归同名形参覆盖实参）**：
    两者都先在**调用者栈帧（Caller
    Frame）**下遍历实参表达式，求出结果存入临时数组
    `ExpressionResult[]`；随后才调用
    `PushStackFrame`，在新栈帧中为每个形参调用 `CreateLocalVariable`
    并通过 `ExpressionResult.Set(arg)` 拷入。因此递归调用 `Fib(n - 1)`
    时，`n - 1` 读到的永远是调用者自己的 `n`。
2.  **【核心性能差异】自定义表达式（`CustomExpression`）不消耗 25
    条/帧指令配额！**
    -   `CallCustomInstruction` 返回 `customInstruction.Next` 交给 VM
        调度循环单步推进------函数体里有 50 条语句就要消耗 50
        条指令配额（横跨 2 个渲染帧）。
    -   `CallCustomExpression.Evaluate` 在**单次 C# `Evaluate`
        递归调用栈内部**直接执行 `PushStackFrame(null)` $\to$
        `customExpression.Evaluate(context)` $\to$
        `PopStackFrame()`！无论你的自定义表达式嵌套了多么庞大的三元条件（`ConditionalExpression`）或递归运算（不超过
        100 层调用栈），对于外层 `Thread.ProcessNext`
        而言，**它仅仅外包在宿主指令（如
        `set result to [MyCustomExpr(...)]`）的一次求值内，总共只消耗
        `1` 条指令配额，且保证在单个渲染帧内原子算完！**

### 4.4 运行态热存档 XML 结构（`<Process>` 序列化）

当 `SaveFlightProgram == true`
时，`FlightProgramData.GenerateStateXml`（RVA `0x2833C5C`）调用
`FlightProgramScript.UpdateXml`（`0x2833D78`）与
`Process.Serialize`（`0x1BB47E4`）： 1. 为 `<Program>`
树中每一个指令节点赋予唯一整数属性 `id="0"`, `id="1"`, ... 2.
将当前全局变量实时值写入 `<Variables>`。 3. 生成
`<Process startThreadIndex="...">` 节点，其内部逐个序列化活跃
`<Thread currentInstruction="id">`（及待启动线程），每个线程内按栈底到栈顶顺序写出
`<StackFrame returnInstruction="id">`，内含该栈帧的局部变量
`<Variables>` 与 `<NodeStates>`（保存
`<Node id="..." state="double_val" />`，即 `WaitSeconds`
已经等待了多少秒、`For` 循环跑到了哪个数）。

------------------------------------------------------------------------

## 5. 动态类型系统（`ExpressionResult`）、5×5 隐式转换矩阵与 `_result` 引用别名机制

### 5.1 `ExpressionResult`（TD `6896`）内存布局与多态惰性缓存

Vizzy 所有变量、列表元素和表达式返回值均封装为引用类型
`ExpressionResult`（实例大小 `0x4C` = 76 字节）：

    Offset  Size  Type                          Field Name
    ——  ----  ————————----  ————————---
    +0x08   2B    Nullable<bool>                _bool          (缓存的布尔值)
    +0x0C   4B    List<ExpressionListItem>      _list          (列表底层容器引用)
    +0x10   16B   Nullable<double>              _number        (缓存的 IEEE-754 float64 双精度数)
    +0x20   1B    bool                          _resetCaches   (脏标记：写入新值后置 true，首次读取时清空非主类型缓存)
    +0x24   4B    string                        _text          (缓存的 UTF-16 字符串引用)
    +0x28   32B   Nullable<Vector3d>            _vector        (缓存的三维双精度向量: hasValue + 3×double)
    +0x48   4B    ExpressionType (int32)        <ExpressionType>k__BackingField
                                                枚举值: Bool=0, List=1, Text=2, Number=3, Vector=4

**惰性解析缓存机制（Lazy Coercion Cache）**：\
当调用 `set_TextValue("3.1415926")`（`0x1BAF3E8`）时，`ExpressionType`
被设为 `Text (2)`，`_text` 存入字符串，且
`_resetCaches = true`。第一次对其调用
`get_NumberValue()`（`0x1BAEDFC`）时： 1. 检测到
`_resetCaches == true`，调用 `ResetCaches()`（`0x1BB02C0`）清空 `_bool`
/ `_number` / `_vector` / `_list`（仅保留主类型 `_text`）。 2. 调用
`CastToNumber()` 执行
`double.TryParse("3.1415926", ...)`，并将解析结果缓存回 `_number`。 3.
在下次被修改前，反复以数值读取该文本变量**直接命中 `_number`
缓存，零字符串重复解析开销**！

### 5.2 全量 5×5 隐式类型转换真值矩阵

通过对
`CastToBool`（`0x1BB0354`）、`CastToList`（`0x1BB0574`）、`CastToNumber`（`0x1BB05F0`）、`CastToText`（`0x1BB0780`）、`CastToVector`（`0x1BB09E8`）及
`TryParseVector`（`0x1BAE96C`）的逐指令反汇编，得到零歧义的底层转换规则表：

  --------------------------------------------------------------------------
  源主类型 `.BoolValue` (`CastToBool`) `.NumberValue` (`CastToNumber`)
  `.TextValue` (`CastToText`) `.VectorValue` (`CastToVector`) `.ListValue`
  (`CastToList`) `ExpressionType`\\
  $\downarrow$\\
   目标读取属性\\
  $\rightarrow$\\
  --------------------------------------------------------------------------

  ------------------------------    ---------------------
  --------------------------------- ----------------------------------------
  ------------------------------    ------- **`Bool (0)`** 原值 `b` `true`
  $\to$ ```1.0``<br>```{=html}\`f   alse`$\to$`0.0\``"true"\` 或
  **`(0, 0, 0)`** 空/新建单元素外   空列表 `[]` `"false"`（全小写）

**`List (1)`** **`false`**（即使列表非空也为 **`0.0`**（不是列表长度！）
格式化列表计数描述文本 **`(0, 0, 0)`** 原底层 `List<ExpressionListItem>`
`false`！）

**`Text (2)`** `s.ToLower() == "true"` **或**
`double.TryParse(s)`；解析失败返回 **`0.0`** 原字符串 `s`（`null` 则
`TryParseVector(s)` 解析 `"(x, y, z)"`
若文本含换行/分隔？否，`CastToList` `NumberValue != 0.0`（故 `""`） 或
`"x,y,z"`；失败返回 **`(0, 0, 0)`** 非 `List` 类型统一新建空 `List`
`"1"`、`"-0.5"`、`"TRUE"` 均为\
`true`；`"false"`、`"0"`、`"abc"`\
为 `false`）

**`Number (3)`** **`x != 0.0`**（说明：VFP 原双精度值 `x` (`double`)
`x.ToString()` **`(0, 0, 0)`**（说明：**不会**广播为 空列表 `[]`
`vcmp.f64 NaN, #0` 置 `Z=0`，故 `(x,x,x)`！）\
**`NaN` 转为 `true`！**）

**`Vector (4)`** **`false`**（即使非零向量也为 **欧氏模长
`Vector3d.ToString()`，格式 原三维向量 `(x, y, z)` 空列表 `[]`
`false`！） $\|\mathbf{v}\|_2 = \sqrt{x^2+y^2+z^2}$**（直接调
`"(x, y, z)"`\
`Vector3d.magnitude` @ `0x1BB06D8`！）\
----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

> **重要用法**：由于 `Vector -> Number` 底层直接返回向量的模长
> $\|\mathbf{v}\|_2$，在 Vizzy
> 中把一个向量积木直接塞进任何数学数值槽位（例如 `[Velocity] * 1` 或
> `round([Position])`），**等价于隐式求模
> `length of [vec]`**！反之，把非零向量直接塞进 `if [vec]`
> 布尔槽位会恒为 **`false`**！

### 5.3 值拷贝 vs 列表引用传递（`ExpressionResult.Set`）

在变量赋值（`set var to ...`）或函数传参时，调用
`ExpressionResult.Set(ExpressionResult src)`（RVA `0x1BB109C`）： - 当
`src` 为 `Bool`、`Number`、`Text`、`Vector`
时：按值拷贝对应的标量/结构体字段。 - **当 `src` 为 `List (1)`
时**：拷贝的是底层 `List<ExpressionListItem>`
的**托管对象引用指针**！因此把列表变量 `A` 赋给
`B`（`set B to A`）或传入自定义指令参数后，对 `B` 执行
`add / insert / set / remove / clear` **会同步原地修改列表
`A`**（引用语义）。

### 5.4 AST 节点 `_result` 原地复用与【重大逆向发现 #4】`letter [i] of [text]` 越界脏读缓存 Bug

为了避免每帧产生 GC 垃圾，几乎所有 `ProgramExpression` 子类都在对象字段
`+0x20` 或 `+0x24` 处持有一个单例
`private ExpressionResult _result`，每次 `Evaluate` 时原地改写
`this._result` 并将其引用返回。**全系统仅有两处例外会
`new ExpressionResult()`**： 1.
`CustomExpression.Evaluate`（`0x1BCF1B0`）：防止自定义表达式递归调用自身时内层覆盖外层的返回值。
2.
`ListOperatorExpression.EvaluteGet`（`0x1BD0E98`）：读取列表元素时新建
`ExpressionResult` 拷贝元素值，防止后续算子修改 `_result`
时意外篡改列表内存储的原元素。

然而，这种原地复用 `_result` 的优化在
**`StringOperatorExpression.EvaluateLetterOp`（`letter [i] of [text]`，RVA
`0x1BDACE8`）** 中引发了一个隐蔽的**越界脏读 Bug**：

``` arm
; StringOperatorExpression.EvaluateLetterOp @ 0x1bdad20..0x1bdadc8
0x1bdad28: bl   StringOperatorExpression.LeftInt ; r7 = (int)index (1-based 字符下标)
0x1bdad3c: bl   StringOperatorExpression.GetText ; r0 = 目标字符串 str
0x1bdad40: subs r5, r7, #1                       ; r5 = r7 - 1 (转为 0-based 下标)
0x1bdad44: bmi  #0x1bdadc8                       ; 若 index < 1 (r5 < 0) -> 直接跳到函数结尾返回！未清空 _result！
...
0x1bdad58: ldr  r0, [r6, #8]                     ; r0 = str.Length
0x1bdad5c: cmp  r5, r0
0x1bdad60: bge  #0x1bdadc8                       ; 若 index > str.Length -> 直接跳到函数结尾返回！未清空 _result！
...
0x1bdadc4: bl   ExpressionResult.set_TextValue   ; 仅在合法范围内才会更新 this._result！
0x1bdadc8: add  sp, sp, #8
0x1bdadcc: pop  {r4, r5, r6, r7, fp, pc}         ; 外层 Evaluate 紧接着返回 this._result ([r4, #0x24])！
```

-   **Bug 表现**：当同一个 `letter [i] of [text]` 积木块在循环中第 1
    次取 `letter 2 of "ABC"` 得到 `"B"`（写入 `this._result`），第 2
    次下标越界取 `letter 5 of "ABC"`（或
    `letter 0 of "ABC"`）时，它**不会返回空串
    `""`**，而是**原封不动返回上一次合法求值残留的脏字符
    `"B"`**！（若从未合法执行过，则返回未初始化的默认空结果）。
-   **安全替代方案**：改用
    `letters [i] to [i] of [text]`（`EvaluateSubstringOp` @
    `0x1BDADE0`），后者在每次越界时都会显式生成 `""` 写入
    `this._result`。

------------------------------------------------------------------------

## 6. 全量 27 条指令与 18 类表达式的底层执行语义精解

### 6.1 控制流与延时指令精确语义（那些官方文档从未说明的底层细节）

#### （1）分支链：`IfInstruction`（`0x1BC67B8`）与 `ElseIfInstruction`（`0x1BC3784`）

-   `ElseIf`（`else` 实际就是不带条件或条件恒真的 `ElseIfInstruction`
    变体）在 AST 中存储为顶层 `IfInstruction` 的兄弟/附属链，而整条
    `if - else if - else` 块之后的下一条语句挂在 `IfInstruction.Next`。
-   当条件为真进入某个子块前，把 `IfInstruction.Next` 作为
    `ReturnInstruction` 压入
    `CallStack`，从而子块跑完弹栈后直接跳过后续所有 `else if / else`
    分支。

#### （2）三大循环：`While`（`0x1BCDA6C`）、`Repeat`（`0x1BC68A0`）与 `For`（`0x1BC3848`）

  ---------------------------------------------------------
  循环指令 `NodeStates[this]` 每轮迭代是否重算边界/步长？
  关键边界行为与隐藏陷阱（经反汇编验证） 存储内容\\
  ---------------------------------------------------------

  ------------------------------------------------
  --------------------------------------------------
  **`while [cond]`** 不使用 `NodeStates` 每轮重算
  `cond.BoolValue`
  若循环体为空（`FirstChild == null`）且
  `cond == true`，单步返回 `this` 形成每帧吃满 25
  条指令的原地空转死循环。

**`repeat [N]`** 已完成迭代次数 **每轮重算 比较逻辑为
`count`（`double`，初值 `(int)N`**（`vcvt.s32.f64`
`(int)count < (int)N`；在循环体内部动态修改 `0.0`） 向零截断） `N`
所引用的变量会实时改变剩余循环次数；`N <= 0` 或 `N = 0.9` 时 `0`
次跳过。

**`for [i] from [A] to [B] by [S]`** 当前循环变量精确双精度值 `from (A)`
**仅首轮算 1 **【隐藏整数截断陷阱】**在 `0x1BC39D4`，终点
`cur`（`double`） 次**；`<br>`{=html}**每轮重算 `to (B)` 被
`vcvt.s32.f64` **截断为 32 `(int)to` 与 `(double)step`！\*\*
位有符号整数 `(int)B`\*\* 再转回 `double` 与 `cur` 比较（而起点 `A`
和步长 `S` 却保留完整双精度 `double`）！`<br>`{=html}因此
`for i = 0 to 0.9 by 0.2` 中 `to` 被截断成 `0`，只跑 `i = 0`
一次就结束！`<br>`{=html}此外：① `step == 0.0` 立即退出循环防卡死；②
`step > 0` 判定 `cur <= (int)to`，`step < 0` 判定 `cur >= (int)to`；③
每轮开头强制用 `NodeStates[this]` 覆盖循环变量 `i`，故**在循环体内手动
`set i to 999` 无法提前跳出循环**，下一轮开头 `i` 又会被 `NodeStates`
还原！ ------------------------------------------------

#### （3）`BreakInstruction`（`0x1BC2410`）的跨栈帧穿透特性

`break` 执行一个 `while (CallStack.Count > 0)`
弹栈循环，直到弹出的栈帧其
`ReturnInstruction.StopBreakPropagation == true`（仅有继承自
`LoopInstruction` 的 `While`/`Repeat`/`For` 重写该属性为
`true`），然后返回 `loop.Next` 并清理 `NodeStates`。\
- **跨函数穿透效应**：如果你在一个 `while` 循环里调用了自定义指令
`MySubroutine`，而在 `MySubroutine` 内部（自身没有循环）写了一条
`break`，`BreakInstruction` 会**一路弹出 `MySubroutine`
的函数栈帧，直接打断外层调用者的 `while`
循环**！若一直弹空整个线程调用栈都没遇到循环，该线程直接正常结束。

#### （4）`WaitSecondsInstruction`（`0x1BCD630`）vs `WaitUntilInstruction`（`0x1BCD948`）的同帧/跨帧差异

-   **`wait until [cond]`**：首次执行时若
    `cond.BoolValue == true`，立即返回 `this.Next`
    **在当前同一帧无缝继续往下执行**（仅耗 1 条指令，0 帧延迟）；若为
    `false`，返回 `this` 并置 `Wait = true` 让出本帧。
-   **`wait [T] seconds`**：从当前帧 `NodeStates[this]`
    读取之前已累计秒数 `d8`（首次进入时 `d8 = 0.0`），计算
    `d9 = d8 + context.DeltaTime`：
    -   若 `d9 < T`：存入 `NodeStates[this] = d9`，置
        `Wait = true`，返回 `this`（下帧继续停在本指令）。

    -   若 `d9 >= T`（等待期满）：移除 `NodeStates[this]`，返回
        `this.Next`，**但注意 `0x1BCD7F4` 的特判**：

        ``` arm
        0x1bcd7f4: vcmp.f64 d8, #0     ; 检查进入本帧前累计时间 d8 是否为 0.0（即首次踏入该 wait 指令）
        0x1bcd7f8: vmrs     apsr_nzcv, fpscr
        0x1bcd7fc: movweq   r0, #1     ; 若 d8 == 0.0（例如 wait 0 seconds），强制置 wait = true 让出当前帧！
        0x1bcd800: strbeq   r0, [r6]   ; 反之若 d8 > 0.0（跨帧等待刚满点），wait 保持 false，当前帧立刻继续执行后续指令！
        ```

    -   **精确结论**：`wait 0 seconds` **保证严格让出 1
        个渲染帧**（是标准的"下一帧继续 / Yield One Frame"原语）；而
        `wait 0.5 seconds` 在第 $N$ 帧累加满 `0.5s`
        的那一瞬间，**不会多浪费 1 帧**，立即在第 $N$
        帧剩余指令配额内紧接着执行 `wait` 下方的代码！

------------------------------------------------------------------------

### 6.2 算术、比较、布尔、字符串与列表表达式的底层特异点

#### （1）【重大逆向发现 #5】除零安全归零保护与 `random` 单精度截断（`BinaryOperatorExpression` @ `0x1BCE55C`）

通过对数值与向量二元算子全分支的反汇编验证： 1. **全局除零归零保护**： -
标量除法 `a / b`（`0x1BCE89C`）与取模 `a % b`（`0x1BCE818`，底层调用 C
`fmod(double, double)`）：先执行 `vcmp.f64 d9, #0`；**当除数 `b == 0.0`
时，直接跳过除法指令返回 `0.0`**（绝不会产生 `Infinity`、`NaN` 或
`DivideByZeroException`）！ - 向量除以标量 `vec / s`（`0x1BCE1E0`）：当
`s == 0.0` 时，直接返回零向量 **`(0, 0, 0)`**！ - 向量归一化
`norm(vec)`：零向量安全返回 `(0, 0, 0)`。 - *注：唯独生成 `NaN`
的常见途径是 `0 ^ -1` / `(-1) ^ 0.5`（`Math.Pow`）或
`asin(2.0)`（`MathFunctionExpression`）。* 2.
**`random [min] to [max]`（`op="rand"`，`0x1BCE860`）只有 32 位单精度
`float` 分辨率**：
`arm    0x1bce860: vcvt.f32.f64 s0, d10    ; 将 double min 降精度截断为 float32！    0x1bce868: vcvt.f32.f64 s2, d9     ; 将 double max 降精度截断为 float32！    0x1bce874: bl           Random.Range ; 调用 UnityEngine.Random.Range(float, float)（双闭区间 [min, max]）    0x1bce87c: vcvt.f64.f32 d8, s0     ; 再升回 double`
因此当随机区间超过 $2^{24} \approx 1.677 \times 10^7$
时，低位有效数字会被 `float32` 尾数截断。 3.
**多态向量/标量路由规则（`0x1BCDDEC`）**： - 当左值或右值满足
`IsVectorOrVectorAsText`（即 `Vector` 类型，或形如 `"(1, 2, 3)"` 的
`Text` 字符串！）时，自动路由到 `EvaluateAsVectors`（支持
`vec + vec`、`vec - vec`、`vec * scalar`、`scalar * vec`、`vec / scalar`）；否则路由到
`EvaluateAsNumbers`。 - 说明：`atan2` 在二元算子中参数顺序为
`atan2(lhs, rhs)` $\to$ `Mathd.Atan2(y=lhs, x=rhs)`，且 Vizzy
所有三角函数（`sin/cos/tan/asin/acos/atan/atan2` 及向量夹角 `angle`）?
**待核验：弧度制与角度制**：`Mathd.Atan2` 返回弧度还是角度？在
`MathFunctionExpression` 中存在独立的 `rad2deg` / `deg2rad` 算子，底层
`Math` / `Mathd`
标准三角函数以**弧度（rad）**还是**角度（deg）**运算，仍需结合 Funk
实现或实机测试确认（Vizzy 标准块提供 `sin/cos`
默认按弧度或角度转换器配套使用，而 Funk 引擎内置 `sind/cosd` 与
`sin/cos`）。

#### （2）【重大逆向发现 #6】比较算子 `ComparisonExpression`（运行时 `_op`：`=`, `<`, `>`, `<=`, `>=`）的纯数值比较陷阱

完整反汇编 `ComparisonExpression.Evaluate`（RVA
`0x1BCF4B0 .. 0x1BCF6E8`，全函数共 616
字节，无任何其他隐藏分支）暴露了一个底层事实：

> **重要 XML 序列化勘误（由 `AutoOrbit.xml` / `G5.xml`
> 对照确认）**：上面的符号是 C# 运行时内部 `_op`，不等于 Vizzy XML 的
> `Comparison@op` 字符串。XML 必须写 `=`、`l`、`g`、`le`、`ge`；写成
> `&lt;`、`&gt;`、`&lt;=`、`&gt;=` 虽然仍是合法
> XML，却不是这些比较积木的有效序列化枚举。

``` csharp
// RVA: 0x1BCF4B0 — 依据……机器码还原（参见 0x1BCF518..0x1BCF6E8）
public override ExpressionResult Evaluate(IThreadContext context)
{
    double a = base.GetExpression(0).Evaluate(context).NumberValue; // [0x1BCF560] 无条件转为 double！
    double b = base.GetExpression(1).Evaluate(context).NumberValue; // [0x1BCF5B8] 无条件转为 double！

    bool res = false;
    if (this._op == "=")       res = (a == b); // vcmp.f64 + movweq (零容差精确相等)
    else if (this._op == "<")  res = (a <  b); // vcmp.f64 + movwmi
    else if (this._op == ">")  res = (a >  b); // vcmp.f64 + movwgt
    else if (this._op == "<=") res = (a <= b); // vcmp.f64 + movwls
    else if (this._op == ">=") res = (a >= b); // vcmp.f64 + movwge

    this._result.BoolValue = res;
    return this._result;
}
```

**这一逆向结论解释了无数 Vizzy 玩家的"灵异 Bug"**： 1. **`"="` 积木在
`ComparisonExpression`
下只能比较数值，无法正确比较两个非数字字符串或两个同模不同向的向量！** -
如果你写 `"Apollo" = "Soyuz"`：两边调用 `.NumberValue`
解析失败**双双变成 `0.0`**，随后 `0.0 == 0.0` 返回 **`true`**！ -
如果你写 `(1, 0, 0) = (0, 1, 0)`：两边调用 `.NumberValue`
求出向量模长**双双变成 `1.0`**，随后 `1.0 == 1.0` 返回 **`true`**！ 2.
**如何在 Vizzy 中安全比较字符串或向量相等？** - **字符串相等正道**：使用
`([A] contains [B]) and ((length of [A]) = (length of [B]))`（注意
`StringOperatorExpression.EvaluateContainsOp` @ `0x1BDA4A0`
内部对两边调用了 `.ToLower()`，为大小写不敏感匹配），或者使用
**`EvaluationExpression`（Funk `evaluate` 块）**！ -
**向量相等正道**：使用 `(length of ([v1] - [v2])) < 0.000001`（或
`([v1] dist [v2]) = 0`）！

#### （3）逻辑短路的不对称性：`and / or` 不短路 vs `if-then-else` 表达式短路

-   **`BoolOperatorExpression`（`[A] and [B]` / `[A] or [B]`，RVA
    `0x1BCEA10`）**：**不执行短路求值（Eager Evaluation）**！在判断
    `_op` 之前，`0x1BCEA5C` 和 `0x1BCEA88`
    已经把左右两个子表达式全部求值完毕。若右值包含带副作用的自定义表达式，即使左值为
    `false`（对于 `and`），右值依然会被执行！
-   **`ConditionalExpression`（三元表达式
    `if [C] then [A] else [B]`，RVA
    `0x1BCF720`）**：**严格短路（Short-Circuiting）**！先求
    `expr[0].BoolValue`，为真只求 `expr[1]`，为假只求
    `expr[2]`（`0x1BCF778: mov r1, #2; movwne r1, #1`）。因此递归自定义表达式的递归终止条件**必须**使用
    `ConditionalExpression`（`if n <= 1 then 1 else ...`）才能避免无限递归栈溢出！

#### （4）全系统 1-Based（从 1 开始）索引与边界宽容规则汇总

  ----------------------------------------------------------------
  操作模块 具体算子 索引基准 越界/特殊参数行为（经汇编逐条核实）
  ----------------------------------------------------------------

## --------------------

**字符串 `letter [i] of [s]` **1-based\*\* 截断取整
`(int)i`；**越界存在脏读 `_result` 缓存 Bug**（见 5.4
`StringOperator`\*\* 节）

**字符串 `letters [i] to [j] of [s]` **1-based 闭区间 特判：当
**`j == 0`** 时自动替换为 `StringOperator`\*\* (`substring`)
`[i, j]`\*\*
**`j = s.Length`**（取到末尾，`0x1BDAF30`）！起点/终点自动钳制到
`[0, s.Length]`，越界安全返回 `""`，绝不抛异常

**字符串 `[s] contains [sub]` --- 双端 `ToLower()`
**大小写不敏感**子串匹配（`0x1BDA4CC`） `StringOperator`**

**列表 `ListOperator`** `item [i] in [list]` (`get`) **1-based** 截断
`(int)i`；当 `i < 1` 或 `i > Count` 时安全返回全新空字符串
**`""`（`Text`）**（`0x1BD1058`）

**列表 `set / insert / remove item [i]` **1-based\*\* 修改后自动触发
`OnListModified()` 重置列表文本缓存；`sort` / `SetListInstruction`\*\*
`reverse` 原地重排
---------------------------------------------------------------------------------------------------------------------------------------------------

------------------------------------------------------------------------

### 6.3 全量 27 种 `ProgramInstruction` 与 18 种 `ProgramExpression` 速查字典

#### 表 A：27 种指令节点（`ModApi.Craft.Program.Instructions`）

  -----------------------------------------------------------------
  \# 类名 TypeDef `Execute` RVA 核心功能与底层行为摘要 ----------
  -----------------------------------------------------------------

## --------------------------

1 `EventInstruction` `6939` `0x1BC3840` 6 类事件入口头节点，直接返回
`this.Next`

      2      `CommentInstruction`                        `6934`                  `0x1BC2D60`         注释块，`Style == "comment"`，**唯一 `0` 配额消耗指令**

      3      `WaitSecondsInstruction`                    `6969`                  `0x1BCD630`         按 `DeltaTimeWorld` 累加等待；`wait 0` 强制让出 1 帧，跨帧满点当帧续跑

      4      `WaitUntilInstruction`                      `6970`                  `0x1BCD948`         条件真则当帧零延迟通过；假则每帧消耗 1 条配额轮询挂起

      5      `IfInstruction`                             `6941`                  `0x1BC67B8`         条件分支头，真则压栈进入子块，假则跳向 `ElseIf` 链或 `Next`

      6      `ElseIfInstruction`                         `6938`                  `0x1BC3784`         承载 `else if` 与 `else` 分支

      7      `RepeatInstruction`                         `6950`                  `0x1BC68A0`         定次循环，每轮重算 `(int)limit`

      8      `WhileInstruction`                          `6971`                  `0x1BCDA6C`         条件循环，压栈 `ReturnInstruction = this`

      9      `ForInstruction`                            `6940`                  `0x1BC3848`         步进循环，`from` 算一次，`to` 每轮截断为 `int32`，`step == 0` 立即退出

      10     `BreakInstruction`                          `6930`                  `0x1BC2410`         弹栈直至遇到 `LoopInstruction`，支持跨自定义指令函数栈穿透跳出

      11     `SetVariableInstruction`                    `6966`                  `0x1BCCB74`         变量赋值；非变量节点左值自动按文本名动态创建/写入全局变量

      12     `ChangeVariableInstruction`                 `6933`                  `0x1BC2D68`         变量累加 `var = var.NumberValue + delta.NumberValue`

      13     `SetListInstruction`                        `6962`                  `0x1BCA5B8`         列表 7 操作：`add`, `insert`, `set`, `remove`, `clear`, `sort`, `reverse`

      14     `CustomInstruction`                         `6935`                  `0x1BC2DC4`         用户自定义指令函数定义头节点

      15     `CallCustomInstruction`                     `6932`                  `0x1BC2830`         调用方求参 $\to$ `PushStackFrame(this.Next)` $\to$ 逐帧单步执行函数体

      16     `BroadcastMessageInstruction`               `6931`                  `0x1BC24C4`         按 `BroadcastScope`（本程序 `0` / 本船 `1` / 全船 `2`）发送消息与 `data`

      17     `ActivateStageInstruction`                  `6929`                  `0x1BC238C`         调用 `CraftService.ActivateNextStage()` 触发下一分级

      18     `SetActivationGroupInstruction`             `6951`                  `0x1BC6AD0`         开关指定编号激活组（`AG 1..10` 等）

      19     `SetCraftInputInstruction`（CLR             `6958`                  `0x1BC8ABC`         将 `double` 降转为 `float32` 写入
             内部类名；Vizzy XML 节点为                                                              `Pitch/Yaw/Roll/Throttle/Slider1..4/Translate*`；XML 示例以游戏导出
             `<SetInput>`）                                                                          `<SetInput input="throttle">` 为准，不能把 CLR 类名误当 XML 标签

      20     `LockNavSphereInstruction`                  `6943`                  `0x1BC3D80`         锁定姿态球自动驾驶模式（顺向/逆向/目标/机动节点/自定义俯仰航向角/解锁）

      21     `SetTargetHeadingInstruction`               `6963`                  `0x1BCB23C`         设置自动驾驶目标俯仰角（Pitch）、航向角（Heading）或滚转角（Roll）

      22     `SetTargetInstruction`                      `6964`                  `0x1BCB838`         按天体/载具名称（字符串）或 PCI 坐标向量设置导航目标

      23     `SetTimeModeInstruction`                    `6965`                  `0x1BCB9C8`         切换时间加速倍率档位（`TimeModeType`）

      24     `SwitchCraftInstruction`                    `6967`                  `0x1BCCE00`         将玩家当前操控视角切换到目标 `ICraftNode` 载具

      25     `SetCraftPropertyInstruction`               `6960`                  `0x1BCA468`         通用属性设置指令（委托分派至 `CraftProperties`：PID 增益、燃油传输、MFD
                                                                                                     控件、蜂鸣器音效等）

      26     `SetCameraPropertyInstruction`              `6954`                  `0x1BC6C2C`         控制飞行摄像机模式、FOV、旋转角与距离

      27     `DisplayMessageInstruction` /      `6936, 6945, 6944, 6968`   `0x1BC2EC4 .. 0x1BCCF10`  屏幕 HUD
             `LogMessageInstruction` /                                                               提示、控制台日志、飞行结果日志以及弹出模态输入框挂起等待玩家输入（`UserInput`）
             `LogFlightInstruction` /                                                                
             `UserInputInstruction`                                                                  

------------------------------------------------------------------------

*(注：除去抽象基类 `LoopInstruction` 外，加上
`ElseIf`、`DisplayMessage`、`LogMessage`、`LogFlight`、`UserInput` 共计
27 个具体可执行指令类。)*

#### 表 B：18 种表达式节点（`ModApi.Craft.Program.Expressions`）及 FNV-1a 哈希逆向算子全集

通过逆向 `<PrivateImplementationDetails>.ComputeStringHash`（32 位
FNV-1a，初始值 `0x811C9DC5`，乘数
`16777619`）与全局字面量表碰撞，还原所有内部算子代号：

  ------------------------------------------------------------------
  \# 表达式类名 TypeDef `Evaluate` RVA 内部算子 `_op` / 子模式全集
  ------------------------------------------------------------------

  ------------------ ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
  1 \`ConstantExpres sion`6978`0x1BCF7D8\` 常量字面量（数值、文本、布尔）

  2 \`Var            iableExpression`6898`0x1BB1F20`变量读取（`\_local == true`走调用栈动态作用域查找；`false`查`Process.Variables\`）

  3 \`Bin            aryOperatorExpression`6973`0x1BCDDEC`数值 10 算子：`+`,`-`,`*`,`/`（除零得`0`）,`%`（模零得`0`）,`\^`（`Math.Pow`）,`min`,`max`,`atan2`,`rand`（`float32`精度）；向量 4 算子：`+`,`-`,`*`,`/\`

  4 \`Mat            hFunctionExpression`6987`0x1BD2150`单目数学函数字典：`abs`,`floor`,`ceiling`,`round`,`sqrt`,`sin`,`cos`,`tan`,`asin`,`acos`,`atan`,`ln`,`log`,`deg2rad`,`rad2deg\` 等

  5 \`Com            parisonExpression`6976`0x1BCF4B0`5 算子：`=`,`\<`,`\>`,`\<=`,`\>=`（**全部强转`double\` 比较\*\*）

  6 \`Boo            lOperatorExpression`6974`0x1BCEA10`2 算子：`and`,`or\`（**非短路求值**）

  7 \`Not            Expression`6988`0x1BD28C8`布尔取反`not \[expr\]`（`!expr.BoolValue\`）

  8 \`Con            ditionalExpression`6977`0x1BCF720`三元选择`if \[C\] then \[A\] else \[B\]\`（**严格短路求值**）

  9 \`Vec            torExpression`6992`0x1BDC8A8`由三个标量构造三维向量`vec(x, y, z)\`

  10 \`Vec           torOperatorExpression`6993`0x1BDCA88`向量专有算子：`x`,`y`,`z`分量提取,`length`,`norm`,`dot`,`cross`,`angle`,`dist`,`project`,`scale`,`min`,`max`,`clamp\`

  11 \`Str           ingOperatorExpression`6991`0x1BDA208`7 算子：`length`,`letter`（1-based，越界脏读 Bug）,`substring`（1-based，`end=0`取末尾）,`join`,`contains`（忽略大小写）,`format`（C#`string.Format`）,`friendly\`（单位友好格式化）

  12 \`Lis           tOperatorExpression`6984`0x1BD0A90`列表查询算子：`get`（1-based 索引取值，越界返回`""`）,`length`（元素个数）,`index`（查找元素位置，1-based，未找到返回`0`）,`create\`（切分文本生成列表）

  13 \`Act           ivationGroupExpression`6972`0x1BCDCD8\` 查询指定激活组当前布尔开关状态

  14 \`Cra           ftPropertyExpression`6980`0x1BCF820`读取`CraftProperties\` 注册的 220+ 项飞行遥测、轨道根数、大气、地形、部件属性与坐标变换

  15 \`Pla           netExpression`6990`0x1BD295C`天体星历查询：`mass`,`radius`,`atmosphere`,`soiradius`,`apoapsis`,`periapsis`,`eccentricity`,`inclination`,`rightascension`,`argofperiapsis`,`trueanomaly`,`periapsistime`,`year`,`day`,`solarposition`,`parent`,`childplanets`,`crafts`,`tolatlongasl`,`tolatlongagl\`
                     等

  16 \`Cus           tomExpression`6981`0x1BCF1B0`用户自定义表达式定义包装节点（每次`new ExpressionResult()\` 防递归覆盖）

  17 \`Cal           lCustomExpression`6975`0x1BCEB8C`同步压栈求值自定义表达式（**消耗`0\` 额外指令配额\*\*，共享 100 层栈上限）

  18 \`Eva           luationExpression`6983`0x1BD0600\` 内嵌 **Funk 数学表达式即时编译求值器**（带字符串相等缓存，详见第 8.3 节）
  ------------------ ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

------------------------------------------------------------------------

## 7. 事件分发器（`ProgramEventHandler`）、消息广播路由与并发重入机制

### 7.1 六大事件源与自动注入的根栈帧局部变量表

反汇编 `ProgramEventHandler`（TD `6913`，RVA
`0x1BB6324 .. 0x1BB7BF4`）全部 6
个事件处理函数，确认每当事件触发时，引擎会遍历当前程序中所有匹配的
`<Event>` 积木，调用 `CreateThread`
创建新线程，并在该线程的**栈底根栈帧（Root
`StackFrame`）**中直接注入特定的只读输入局部变量：

  ------------------------------------------------------------------------
  `ProgramEventType` 枚举值 处理函数 RVA 触发时机
  自动注入根栈帧的局部变量及类型 ---------------------- ----------------
  ------------------------------------------------------------------------

  -------------------------------------------------------
  **`FlightStart`** `2` `0x1BB6CC0`
  全新进入飞行场景首帧前（读档恢复不触发）
  *（无注入局部变量）*

  **`PartCollision`** `3` `0x1BB6D64`
  载具任一部件发生物理刚体碰撞 `part`（本方部件名
  `Text`）、`other`（对方物体/地形描述
  `Text`）、`velocity`（相对碰撞速度
  `Vector`/`Number`）、`impulse`（碰撞冲量）

  **`PartExplode`** `4` `0x1BB76F0`
  部件热毁或过载解体爆炸 `part`（爆炸部件的
  `PartData.Name`，`ExpressionType.Text = 2` @
  `0x1BB782C`）

  **`Docked`** `1` `0x1BB6AD8` 两艘载具完成对接锁死
  `craftA` / `craftB`（对接双方载具名/ID）

  **`ChangeSoi`** `0` `0x1BB6324`
  载具跨越希尔球边界切换中心引力天体
  `planet`（新进入的天体名称，`ExpressionType.Text = 2` @
  `0x1BB6450`）

  **`ReceiveMessage`** `5` `0x1BB791C`
  收到精确匹配（**区分大小写 `data`（发送方附带的
  `ExpressionResult` 副本，保留原始
  `String.op_Equality`**）的广播消息
  `Number/Vector/List/Text/Bool` 类型！）
  -------------------------------------------------------

### 7.2 三级消息广播作用域（`BroadcastScope`）路由表

反汇编 `FlightProgramScript.BroadcastMessage`（RVA `0x28346A0` /
`0x2834730`）：

1.  **`CraftProgram = 0`（仅当前航电芯片内部）**：仅回调当前
    `FlightProgramScript._eventHandler.OnReceiveMessage(msg, data)`。
2.  **`Craft = 1`（同载具全芯片总线）**：遍历
    `this.PartScript.CraftScript.FlightProgramScripts`（即同一艘火箭上挂载的所有指令舱/芯片/MFD
    程序），逐一调用其 `ReceiveMessage(msg, data)`（包含发送者自身！）。
3.  **`AllCrafts = 2`（跨载具无线电广播）**：遍历飞行场景中的所有载具节点（`IFlightScene`），对已加载活跃载具直接投递到所有
    `FlightProgramScript`；对未加载物理实体的远距轨道载具，解析其持久化的状态
    XML 检查是否含有对应的 `<Event event="ReceiveMessage">`。

### 7.3 并发重入风险（无互斥锁设计！）

在
`ProgramEventHandler.OnReceiveMessage`（`0x1BB791C .. 0x1BB7B00`）中，**没有检查同一
`<Event>` 是否已有线程正在运行的互斥机制**！ -
**高危场景**：如果你写了一个 `Receive message "BurnControl"`
事件块，内部包含一个持续 10 秒的闭环控制循环（或
`wait 5 seconds`），而发送端每帧广播一次 `"BurnControl"`： 1. 前 50
帧内，**每一帧都会从同一个 `<Event>` 积木孵化出一条全新的并发线程**！50
条线程同时篡改油门和姿态，且瞬间把 25
条/帧的指令配额瓜分殆尽（每条线程每 2 帧才能跑 1 条指令）。 2. 第 51
帧起，`_threads.Count` 撞上 `_maxThreads = 50`
天花板，后续所有事件（包括分级、碰撞、其他消息）全部报错丢弃！ -
**工程防重入范式**：凡是内部含有 `wait`
或耗时循环的事件块，必须在入口第一行用全局布尔锁保护：`if [busy] { ... } else { set busy to true; ...; set busy to false }`。

------------------------------------------------------------------------

## 8. 飞控自动驾驶、PCI/局部/地理坐标系转换与 Funk / `InputController` 变量双向桥接

### 8.1 三大核心坐标系及其底层变换链路（`CraftService` @ `0x22B9A90 .. 0x22BB55C`）

Vizzy
中的三维向量（`Vector3d`）在物理上分属三套截然不同的参考系，混用坐标系是制导算法发散的首要原因：

1.  **PCI 坐标系（Planet-Centered Inertial，天体中心惯性系）**：
    -   **原点**：当前引力影响球（SOI）中心天体的质心。
    -   **轴向**：空间惯性固定（**不随星球自转而旋转**），左手系（继承自
        Unity 世界轴约定，双精度 `Vector3d`，单位 $\text{m}$ 与
        $\text{m/s}$）。
    -   **所属遥测**：`Position`（轨道位置
        $\mathbf{r}$）、`Orbit Velocity`（惯性轨道速度
        $\mathbf{v}_{\text{orb}}$）、`Surface Velocity`（扣除天体自转线速度
        $\boldsymbol{\omega}\times\mathbf{r}$
        后的大气/地表相对速度向量，但**基矢方向仍用 PCI
        轴表达**！）、部件姿态轴向（`Heading / Up / North / East`
        单位矢量）。
2.  **部件/载具局部系（Part / CommandPod Local Frame）**：
    -   纵轴 $+Y$ 指向指令舱机头（Roll 轴/推力正向），$+X$
        指向右侧，$+Z$ 指向腹侧（背向机背）。
    -   **`PCI to Local`（`CraftService.ConvertPCIToLocal` @
        `0x22BA48C`）**：
        $$\mathbf{v}_{\text{unity\_world}} = \text{Planet.PlanetVectorToSurfaceVector}(\mathbf{v}_{\text{PCI}}), \qquad \mathbf{v}_{\text{local}} = \text{Transform.InverseTransformDirection}(\mathbf{v}_{\text{unity\_world}})$$
        （注：先从双精度 PCI 旋入当前浮动原点 Unity
        世界方向，再调用目标部件------缺省为当前指令舱
        `CommandPod`------的
        `Transform.InverseTransformDirection`，内部过了一次单精度
        `Vector3` 旋转矩阵变换）。
    -   **`Local to PCI`（`CraftService.ConvertLocalToPCI` @
        `0x22BA1D8`）**：上述过程的严格逆变换（`TransformDirection`
        $\to$ `SurfaceVectorToPlanetVector`）。
3.  **地理球面坐标向量 `(Lat, Long, Alt)`**：
    -   在 Vizzy 中复用三维向量 `(x, y, z)`
        表示：**`x = 纬度 Latitude (°)`，`y = 经度 Longitude (°)`，`z = 高度 Altitude (m，ASL 海拔或 AGL 离地真高)`**。
    -   转换函数：`ConvertLatLongAslToPlanetPosition`（`0x22B9E38`）与
        `ConvertPlanetPositionToLatLongAsl`（`0x22BB0B0`）在地理经纬高与
        PCI 笛卡尔坐标之间直接互转（计入星球当前自转角与地形高度采样
        `GetTerrainHeight`）。

### 8.2 飞控输入（运行时 `SetCraftInputInstruction` / XML `<SetInput>`）与姿态球锁定（`LockNavSphere`）

-   **`SetCraftInputInstruction.Execute`（`0x1BC8ABC`）**：将表达式双精度结果降转为
    `float32`（`vcvt.f32.f64`），通过委托写入 `ICraftInputs`（`Pitch`,
    `Yaw`, `Roll`, `Throttle`, `Brake`, `TranslateForward/Right/Up`,
    `Slider1..4`）。游戏导出的 Vizzy XML 节点名为
    `<SetInput input="throttle" id="…" style="set-input">…</SetInput>`；该节点与内部
    CLR 类型名不同。输入值在底层控制律中按 $[-1, 1]$（油门/刹车
    $[0, 1]$，若开启双向油门/滑块则为
    $[-1, 1]$）钳制，且**持久保持该设定值直到脚本再次修改或玩家手动接管**。
-   **`LockNavSphereInstruction.Execute`（`0x1BC3D80`）**：直接驱动当前指令舱自动驾驶仪（`INavSphere`），支持
    7 种目标模式枚举分派（`0x1BC4060` 跳转表：`None/Unlock`, `Direction`
    指定 Pitch/Heading, `Prograde`, `Retrograde`, `Target`, `BurnNode`,
    `Current`），其底层双通道姿态 PID 控制器增益可通过 `pid-pitch` /
    `pid-roll` 属性在运行期实时整定（`SetPidGainsPitch` /
    `SetPidGainsRoll` @ `0x22BE4B4`）。

### 8.3 Vizzy 与 Funk 表达式引擎 / `InputController` 的双向无缝桥接

这是《Juno》高级玩家实现**"单帧零延迟微积分与硬件级舵面混控"**的重要接口，逆向
`EvaluationExpression.Evaluate`（RVA `0x1BD0600`）与
`CraftService.<GetInputExpression>`（RVA `0x22C0634`）梳理了其双向机制：

#### 方向一：在 Vizzy 内部调用 Funk 引擎（`evaluate [expression]` 积木，`EvaluationExpression`）

1.  `EvaluationExpression`
    内部持有两个关键缓存字段：`private Delegate _compiledDelegate`（`+0x20`）与
    `private string _lastExpression`（`+0x34`）。
2.  执行时先算出槽位字符串 `exprText`：
    -   **编译缓存命中（`exprText == _lastExpression`，`0x1BD06CC`）**：**跳过词法/语法分析，直接
        `DynamicInvoke`
        之前编译好的强类型委托**（`Func<double>`、`Func<Vector3d>`、`Func<bool>`
        或 `Func<string>`）！
    -   **缓存未命中**：若已有旧委托先调用 `ReleaseInputExpression`
        释放，再调用 `CraftService.GetInputExpression(exprText)` 将 Funk
        表达式编译成原生 C# 表达式树委托并缓存到 `_compiledDelegate`。
3.  **性能优化要点**：如果你把固定公式写成常量字符串塞进
    `evaluate "..."`，它只在第 1 次执行时编译一次，此后每帧仅以 **1 条
    Vizzy 指令配额**的代价就能执行任意复杂的 Funk
    数学公式，同时直接读取当前 Vizzy 的全局变量！**切忌在 `evaluate`
    里用 `join` 拼接每帧变化的数值字符串**（例如
    `join "sin(" [angle] ")"`），否则每帧都会导致 `_lastExpression`
    失配，触发额外的实时语法编译开销，并可能引发 GC 卡顿！直接写
    `evaluate "sin(angle)"` 让 Funk 通过变量 Token 读取 Vizzy 变量
    `angle` 才是零重编译的正道！

#### 方向二：在部件 `InputController`（活塞、铰链、转子、舵面、万向节输入栏）中直接读取 Vizzy 变量！

当部件修饰器（如
`InputControllerScript`，以物理帧/每帧频率运行，**不计入 Vizzy 每帧 25
条指令的配额**！）的 `input` 属性填写了非标准轴名时，Funk 解析器触发
`Context.VariableResolve` 回调进入
`CraftService.<GetInputExpression>g__CustomResolve|54_0`（RVA
`0x22C0634`）： - **读取 Vizzy 标量全局变量**：直接写变量名（如
`PartName.FlightProgram.MyPitchCmd` 或在同域内写
`MyPitchCmd`），底层实例化
**`VizzyNumberVariableToken`**（`0x22C079C`），每帧直接调用
`FlightProgramScript.GetVariableValueAsDoubleAndThrow`（`0x2836B30`）无需额外消耗
Vizzy 指令配额即可读取该全局变量的双精度值！ - **读取 Vizzy
三维向量全局变量（隐藏 `"v:"` 前缀语法！）**：在
`0x22C06A0 .. 0x22C06EC` 中，代码专门检查标识符是否以 2 字符前缀
**`"v:"`** 开头（`name.StartsWith("v:")` $\to$
`name.Substring(2)`）！若带 `"v:"` 前缀，则实例化
**`VizzyVectorVariableToken`**（`0x22C0738`），调用
`GetVariableValueAsVectorAndThrow`（`0x28372A0`）直接把 Vizzy 的
`Vector3d` 变量导入 Funk 向量运算中！

------------------------------------------------------------------------

## 9. 实船样本 `n5.xml` 航电走查与高频制导脚本性能优化/避坑指南

### 9.1 `n5.xml` 实船 `<FlightProgram>` 完整走查

在用户提供的 `n5.xml`（总重 $720,034.23\;\text{kg}$ 的三级入轨运载火箭
`N5`）中，全船 148 个部件里仅有核心舱 **Part
`id="5"`（`CommandDisc1`，位于第 134--148 行）** 挂载了
`<FlightProgram>` 修饰器：

``` xml
<!-- n5.xml Lines 105, 118, 134-148 -->
<Part id="5" partType="CommandDisc1" position="0,24.47741,0" rotation="0,0,0" commandPodId="5" ...>
  ...
  <FuelTank capacity="180000" fuelType="Battery" amount="180000" ... />
  <CommandPod activationGroupNames="Landing Gear,,,,,,Fairing,Solar Panels,RCS,Parachutes" ... />
  <FlightProgram powerConsumptionPerInstruction="0.01" broadcastPowerConsumptionPerByte="0.1">
    <Program name="New Program">
      <Variables />
      <Instructions>
        <Event event="FlightStart" id="0" style="flight-start" pos="-10,-20" />
      </Instructions>
      <Expressions />
    </Program>
  </FlightProgram>
</Part>
```

**逐帧底层执行轨迹还原**： 1. **建造器挂载期**：向 `CommandDisc1`
添加航电时写入 `powerConsumptionPerInstruction="0.01"` 与
`broadcastPowerConsumptionPerByte="0.1"`，并生成带一个空 `FlightStart`
积木（`id="0"`）的默认骨架
`New Program`。由于在建造器内导出而非飞行中途快速存档，无 `<Process>`
子节点。 2. **发射加载期（`FlightStart` @ $t = 0$）**： -
`FlightProgramScript.FlightStart()` 将 `_battery` 绑定至同部件 `id="5"`
的 `Battery` 燃料池（初始电量 `180000`）。 - `StartProgram()` 检测到
`SerializedProcess == null`，构建 `Process`（0 个全局变量），调用
`_eventHandler.OnFlightStart()`，为 `id="0"` 的 `EventInstruction` 创建
`ThreadContext`（由于 `id="0"`
下方未拼接子积木，`eventInstruction.Next == null`，故
`_currentInstruction = null`）排入 `_newThreadContexts[0]`。 3. **第 1
个渲染帧（`FlightUpdate` #1）**： - `_battery.IsEmpty == false`
放行，调用 `_process.Update(dt, 25)`。 - `StartNewThreads()` 将
`_newThreadContexts[0]` 晋升为活跃线程 `_threads[0]`。 -
`Thread.ProcessNext` 检查
`_threads[0]._currentInstruction == null`，弹空根栈帧（0
条指令消耗），返回 `ThreadStepResult.Complete (2)`。 -
`_threads.RemoveAt(0)` 将活跃线程池清空，`_process.Update` 返回
`executed = 0`。 - 瞬时电功率
`_powerConsumption = 0 * 0.01 * 0.001 = 0.0f`，`RemoveFuel(0.0)`。 4.
**第 2 帧及整个飞行周期**：`_threads.Count == 0` 且无其他 `<Event>`
积木注册，每帧 `Process.Update` 在
`0x1BB590C`（`cmp _threads.Count, #0; beq return 0`）直接快速短路返回
`0`，对 `N5` 火箭的 `180000` 电池电量实现 **零损耗待机**。

------------------------------------------------------------------------

### 9.2 高频制导 / 回收控制（PEG / 悬停自杀点火）八大实战黄金铁律

基于本次 `libil2cpp.so`
全量机器码逆向，总结出一份可直接指导高阶制导律编写的底层工程规范：

1.  **打破"每帧 25 条指令"枷锁的两大合法外挂**：
    -   **方法 A（纯 Vizzy
        原生）**：将矩阵乘法、四元数/罗德里格旋转、开普勒方程牛顿迭代、大气阻力积分封装进
        **`CustomExpression`（自定义表达式）**！因为
        `CallCustomExpression` 在单次 `Evaluate`
        内同步压栈算完，**无论内部多复杂都只算宿主语句那 `1`
        条指令配额**，单帧吞吐量可提升数十倍！
    -   **方法 B（Funk 编译委托 + `InputController`
        下沉）**：将高频姿态角速率阻尼环或矢量发动机摆角解算直接写在部件
        `InputController` 的 Funk 栏位（通过 `VarName` / `v:VecVarName`
        读取 Vizzy 慢速制导环算出的期望姿态），或使用常量字符串的
        `evaluate "..."` 积木利用 `_compiledDelegate` 编译缓存。
2.  **严禁在 `evaluate` 积木槽位里动态拼接数字字符串**：永远把变化量放进
    Vizzy 全局变量让 Funk 按名字引用，保证 `_lastExpression`
    字符串恒定不变，命中委托缓存实现零 GC。
3.  **多协程并行时，计算循环务必加
    `wait 0 seconds`**：避免单个忙等线程吃光 25
    条共享配额，导致其他线程的 `WaitSeconds` 因漏接帧 `DeltaTime`
    而发生严重的时间膨胀。
4.  **永远不要用 `=` 积木比较字符串或三维向量**：`ComparisonExpression`
    会先把两边强转为 `double`（非数字文本全变 `0.0`
    恒相等，向量全变模长）！向量判等请用
    `(vecA dist vecB) < 1e-6`，字符串判等请结合 `contains` + `length`
    或用 Funk `evaluate`。
5.  **警惕 `for` 循环终点的 `int32` 截断**：`for i from A to B by S`
    会将终点 `B` 强行向零截断为整数 `(int)B`！若需要小数上限循环（如从
    `0.0` 扫到 `0.8` 步长 `0.1`），请一律改用 `while`
    循环或对整数下标缩放 `i * 0.1`。
6.  **避免使用 `letter [i] of [s]` 处理可能越界的下标**：因其越界不刷空
    `_result` 会读出上一次残留的脏字符，一律改用
    `letters [i] to [i] of [s]`。
7.  **带 `wait` 的事件监听块（尤其是 `ReceiveMessage` 和
    `PartCollision`）必须手写全局布尔互斥锁**：防止高频事件触发孵化出多达
    50 个重入线程撑爆线程池。
8.  **牢记局部变量的"动态作用域"特性**：自定义指令/表达式内未在形参列表声明的局部变量会向上穿透读写调用者的同名局部变量；编写通用库函数时，尽量将所有内部临时变量显式声明在自定义块自己的局部变量/参数栏中，或加上函数名前缀避免栈污染。

------------------------------------------------------------------------

## 工程集成勘误（2026-12-04）：运行时指令语义 ≠ XML 序列化语法

本报告的主体记录了 VM / C# 类内部行为；工程应用还必须核对游戏实际导出的
XML。此前 F9RTLS 集成暴露出以下两处本报告未明确区分的边界：

1.  **比较算子有内部符号与 XML 枚举两层**：C# `ComparisonExpression`
    内部可以使用 `<`、`>`、`<=`、`>=`；游戏导出的 XML 则使用
    `op="l"`、`op="g"`、`op="le"`、`op="ge"`，相等仍是 `op="="`。静态
    XML 解析能通过不代表运行时枚举有效。
2.  **指令 CLR 类名不等于 XML 节点名**：内部类名
    `SetCraftInputInstruction` 对应游戏导出的 Vizzy 节点
    `<SetInput input="throttle">`。不能根据类名自行拼成
    `<SetCraftInput>`；应优先对照真实游戏导出样本。
3.  **项目中的实证后果**：AG1
    等号门能正常显示点火提示，但错误的比较枚举会破坏后续
    While/WaitUntil；无效油门节点也不会向 `ICraftInputs`
    写入推力命令。修正后，工程校验器已同时检查 `SetInput` 节点与
    Comparison 枚举值。
4.  **关于 Funk
    与硬件控制**：表达式可编译、变量可读，不等于执行器有控制权。`InputController`
    的优先级、发动机激活状态、推力矢量、RCS/气动控制能力都必须在游戏内验证；特别是零推力时没有
    RCS 的火箭，不能凭空获得翻转力矩。
5.  **仿真适用范围**：外部闭环仿真只验证其自己的动力学模型和设定的控制输入，不能替代
    Juno 的 Vizzy VM、XML 反序列化、发动机网格/燃料路由及真实转矩验证。

因此后续修改 XML/程序时采用"三重对照"：真实游戏导出样本 →
运行时类型/方法定义 → 游戏内最小测试载具；静态校验需验证枚举值，不只验证
XML well-formed。

## 一致性审校记录（2027-01-01）

本版已处理文档内部可确认的逻辑问题，并对缺乏独立证据的部分保留不确定性：

-   `FlightProgramData` 字段偏移：本报告与配套 Funk
    手册记录不一致，字段偏移暂标为待核验；不得将 `FlightProgramScript`
    的字段偏移与 `FlightProgramData` 混用。
-   指令功耗默认值：本报告记录构造默认 `0.0f`、`n5.xml` 样本
    `0.01`；配套手册曾记为
    `0.02`。在重新核验构造函数和序列化路径前，不能把任一值泛化为所有原版程序的默认值。
-   电池单位：删除未经证明的 kW、kJ、Wh
    换算；当前公式只表示游戏内部数值关系。
-   帧率：删除"高刷新率必然耗电翻倍"的说法。满载时应按每帧执行数量和帧时长累计计算。
-   广播计费：汇编片段读取的是字符串
    `.Length`，不是明确的编码字节数；字段名中的 `Byte`
    不能代替实际计数单位证据。
-   `<Comment>` 配额：本报告记录 `Thread.ProcessNext` 对
    `Style == "comment"`
    有零计费特殊分支；配套手册已同步降级为待核验，避免相互矛盾。

**证据边界：** 本次审校未重新反汇编
`libil2cpp.so`，也未在游戏中复现实验。RVA、字段布局、默认值及 Bug
结论仍需使用相同游戏版本的二进制与 metadata 复核。
