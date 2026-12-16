systemc-rs — SystemC 的 Rust 绑定
=================================

.. image:: https://img.shields.io/crates/v/systemc-rs?label=systemc-rs
   :target: https://crates.io/crates/systemc-rs
   :alt: systemc-rs on crates.io

.. image:: https://img.shields.io/crates/v/systemc-sys?label=systemc-sys
   :target: https://crates.io/crates/systemc-sys
   :alt: systemc-sys on crates.io

.. image:: https://img.shields.io/github/license/akkaze/systemc-rs-docs
   :target: https://github.com/akkaze/systemc-rs-docs/blob/main/LICENSE
   :alt: License

``systemc-rs`` 为 Accellera SystemC 仿真内核提供符合 Rust 习惯的安全封装：
用类型化信号、时钟、事件和模块进程搭建模型，由原生 C++ 内核负责调度、
delta 周期和仿真时间；同时提供 TLM-2.0 的套接字、通用负载与 LT/AT 传输。


两个 crate
----------

.. list-table::
   :header-rows: 1
   :widths: 22 30 48

   * - crate
     - 角色
     - 内容
   * - ``systemc-sys``
     - 底层 FFI 绑定
     - ``extern "C"`` 门面（``shim/``）+ 手写绑定；构建脚本负责定位并链接 SystemC
   * - ``systemc-rs``
     - 高层安全封装
     - ``Time`` / ``Signal`` / ``Port`` / ``Fifo`` / ``Module`` / ``Simulator`` / TLM-1/2

整体分层：

.. code-block:: text

   你的 Rust 模型
        │  安全 API（RAII 句柄、泛型信号、闭包进程）
   systemc-rs
        │  原始声明，零额外抽象
   systemc-sys  ──  shim/systemc_shim.cpp  ──  libsystemc（2.3.x / 3.0.x）
                                                      │
                                                  C++ 仿真内核


三十秒示例
----------

.. code-block:: rust

   use systemc_rs::{Clock, Module, Signal, Simulator, Time};

   let clock = Clock::new("clock", Time::from_ns(10.0));
   let reset = Signal::<bool>::with_initial("reset", true);
   let count = Signal::<u32>::new("count");

   let counter = Module::new("counter");
   counter.method("increment", &[clock.posedge_event()], true, {
       let (reset, count) = (reset.clone(), count.clone());
       move || {
           if reset.read() {
               count.write(0);
           } else {
               count.write(count.read().wrapping_add(1));
           }
       }
   });

   Simulator::run(Time::from_ns(25.0));
   reset.write(false);
   Simulator::run(Time::from_ns(100.0));
   println!("count = {}", count.read());


文档目录
--------

.. toctree::
   :maxdepth: 2
   :caption: 入门

   intro/overview
   intro/setup
   intro/quickstart
   intro/examples

.. toctree::
   :maxdepth: 3
   :caption: 教程

   tutorials/index

.. toctree::
   :maxdepth: 2
   :caption: 参考

   api/index
   api/cheatsheet
   intro/architecture

.. toctree::
   :maxdepth: 2
   :caption: 项目

   intro/development
   intro/release_notes
   intro/references
