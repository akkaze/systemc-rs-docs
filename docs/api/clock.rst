时钟
====

``Clock`` 对应 ``sc_clock``，本质是一个周期性翻转的 ``bool`` 信号。

创建
----

.. code-block:: rust

   // 周期 10ns、占空比 50%、从 0 时刻开始、先进入高电平
   let clock = Clock::new("clock", Time::from_ns(10.0));

   // 自定义：周期 8ns、占空比 25%、延迟 2ns、先低后高
   let clock = Clock::with_options(
       "clock",
       Time::from_ns(8.0),
       0.25,
       Time::from_ns(2.0),
       false,
   );

读取
----

.. code-block:: rust

   clock.read();     // bool
   clock.period();   // Time::from_ns(10.0)

事件
----

.. code-block:: rust

   let pos = clock.posedge_event();
   let neg = clock.negedge_event();

   let m = Module::new("sampler");
   m.method("sample", &[pos], true, move || { /* 上升沿逻辑 */ });

与信号的差别
------------

* ``Clock`` 自带驱动进程，不需要也不允许手工 ``write``；
* ``Clock`` 只能作为事件源或波形追踪对象使用；
* 若需要在模块中处理时钟，用 ``posedge_event`` / ``negedge_event`` 注册进程，
  而不是轮询 ``read()``。
