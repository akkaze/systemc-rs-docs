信号
====

``Signal<T>`` 对应 ``sc_signal<T>``，是共享句柄：``clone`` 后指向同一个底层信号，
可以自由地移动进多个进程闭包。

支持的值类型
------------

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - 类型
     - 说明
   * - ``bool``
     - 额外提供 ``posedge_event`` / ``negedge_event``
   * - ``i32`` / ``u32`` / ``i64`` / ``u64``
     - 整数信号
   * - ``f32`` / ``f64``
     - 浮点信号

这些类型实现了公开 trait ``SignalValue``，它负责把统一句柄转换为具体类型的
读写操作。

创建
----

.. code-block:: rust

   let reset = Signal::<bool>::with_initial("reset", true);
   let count = Signal::<u32>::new("count");          // 默认值 0
   let ratio = Signal::<f64>::with_initial("ratio", 0.5);

读写
----

.. code-block:: rust

   count.write(3);
   let value = count.read();      // 仍是旧值，write 在下一个 delta 生效

事件
----

.. code-block:: rust

   let changed = count.value_changed_event();   // 任意类型都有

   let valid = Signal::<bool>::new("valid");
   let rising = valid.posedge_event();          // 仅 bool 信号
   let falling = valid.negedge_event();

``Signal<bool>`` 的边沿事件示例：

.. code-block:: rust

   let ready = Signal::<bool>::new("ready");
   let m = Module::new("monitor");
   m.method("on_rise", &[ready.posedge_event()], true, {
       let ready = ready.clone();
       move || println!("ready -> {}", ready.read())
   });

约束
----

* 信号的初始值在创建时确定，之后由 ``write`` 驱动；
* 信号对象与仿真进程同生命周期，不提供显式释放；
* 结构连接（把信号交给进程监听）必须发生在第一次 ``Simulator::run`` 之前。
