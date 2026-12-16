结构规则与宿主模块
==================

SystemC 把模型分为**结构（structure）**与**行为（behavior）**。本封装用 Rust
闭包表达行为，但结构仍受 SystemC 内核约束。

哪些对象属于结构
----------------

.. list-table::
   :header-rows: 1
   :widths: 34 22 44

   * - 对象
     - 创建时机
     - 原因
   * - ``Module``
     - 仿真开始前
     - 加入对象树并注册进程
   * - ``Signal`` / ``Clock``
     - 仿真开始前
     - 属于 elaboration 结构
   * - ``Port`` / ``AnalysisPort``
     - 仿真开始前
     - SystemC 要求端口属于模块
   * - ``Fifo`` / ``TlmFifo``
     - 仿真开始前
     - ``sc_prim_channel`` 不允许运行期创建
   * - ``Mutex`` / ``Semaphore``
     - 仿真开始前
     - 同样是 prim channel
   * - ``TlmInitiator`` / ``TlmTarget``
     - 仿真开始前
     - 套接字参与 elaboration 绑定
   * - ``Event``
     - 任意时刻
     - 纯同步对象，可动态创建
   * - ``spawn_thread``
     - 任意时刻
     - ``sc_spawn`` 的动态进程

运行期误建结构会直接触发 SystemC 报告错误；由于 C++ 异常不能穿过 Rust
栈，进程会终止，因此务必遵守上表。

为什么端口需要宿主模块
----------------------

SystemC 规定端口必须挂在某个 ``sc_module`` 下。本封装为每个端口/analysis
端口创建一个独立的宿主模块：

* 端口对象在宿主模块的构造期间创建；
* ``sc_module_name`` 作为派生类构造参数传入，保证端口创建时层次栈仍然有效；
* 端口绑定只影响连接关系，不改变宿主模块的调度行为。

对使用者而言，只需要记住：**先创建结构，再 ``Simulator::run``**。

推荐的建模顺序
--------------

.. code-block:: rust
   :caption: 标准的建模骨架

   // 1. 时间精度（必须在任何模块创建之前）
   systemc_rs::Simulator::set_time_resolution(Time::from_ps(1.0));

   // 2. 结构：信号、时钟、端口、通道、套接字
   let clk = Clock::new("clk", Time::from_ns(10.0));
   let sig = Signal::<u32>::new("sig");
   let port = Port::<u32>::input("in");
   port.bind(&sig);

   // 3. 行为：进程注册与动态敏感表
   let m = Module::new("m");
   m.method("p", &[clk.posedge_event()], true, move || { /* ... */ });

   // 4. 波形（可选）
   let mut trace = TraceFile::create_vcd("waves.vcd");
   trace.signal("sig", &sig);
   trace.open();

   // 5. 推进仿真
   Simulator::run(Time::from_us(1.0));

   // 6. 收尾与断言
   trace.close();
   assert_eq!(sig.read(), 0);

层次浏览
--------

结构创建完成后，可以用 :doc:`../../api/hierarchy` 中的接口检查对象树：

.. code-block:: rust

   for object in top_level_objects() {
       println!("{} : {}", object.name(), object.kind());
       for child in object.children() {
           println!("  {} : {}", child.name(), child.kind());
       }
   }
