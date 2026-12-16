流水线：端口互连与延迟分析
==========================

完整代码：``systemc-rs/examples/pipeline.rs``。

建模目标
--------

一个三级时序流水线，每级在时钟上升沿采样上一级的输出并加一：

.. code-block:: text

   source ──► [stage1] ──s1──► [stage2] ──s2──► [stage3] ──► result

由于信号写在 update 阶段才生效，每级天然形成一个时钟周期的延迟。

实现
----

.. code-block:: rust
   :caption: examples/pipeline.rs

   use systemc_rs::{Clock, Module, Port, Signal, Simulator, Time};

   fn main() {
       let clock = Clock::new("clock", Time::from_ns(10.0));
       let source = Signal::<u32>::with_initial("source", 100);
       let s1 = Signal::<u32>::new("s1");
       let s2 = Signal::<u32>::new("s2");
       let result = Signal::<u32>::new("result");

       let stage = |name: &str, input: &Signal<u32>, output: &Signal<u32>| {
           let in_port = Port::<u32>::input(&format!("{name}_in"));
           in_port.bind(input);
           let out_port = Port::<u32>::output(&format!("{name}_out"));
           out_port.bind(output);

           let module = Module::new(name);
           module.method("pass", &[clock.posedge_event()], true, move || {
               out_port.write(in_port.read() + 1);
           });
           module
       };

       let _s1 = stage("stage1", &source, &s1);
       let _s2 = stage("stage2", &s1, &s2);
       let _s3 = stage("stage3", &s2, &result);

       Simulator::run(Time::from_ns(50.0));
       println!("result = {}", result.read());
   }

为什么每级只加一，结果却延迟三个周期
------------------------------------

.. list-table::
   :header-rows: 1
   :widths: 15 17 17 17 34

   * - 上升沿
     - s1
     - s2
     - result
     - 说明
   * - 10 ns
     - 101
     - 0
     - 0
     - stage1 采样 source
   * - 20 ns
     - 101
     - 102
     - 0
     - stage2 采样到上一级的新值
   * - 30 ns
     - 101
     - 102
     - 103
     - result 首次有效

``Module`` 与端口的生命周期
---------------------------

``stage`` 返回的 ``Module`` 被绑定到 ``_s1`` 等变量，保证仿真期间不被释放。
端口则移动进闭包，由进程回调持有。信号是共享句柄，不需要额外生命周期管理。

.. tip::

   多级模块不必都写在 ``main`` 里。把“端口 + 进程”的构造封装成函数或结构体
   方法，就得到了可复用的硬件组件，这与 C++ 中把成员端口放进 ``sc_module``
   的做法等价。
