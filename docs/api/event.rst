事件
====

``Event`` 对应 ``sc_event``，是一个可复制的轻量句柄。信号内部的变化事件、边沿
事件与用户独立创建的事件共用这一类型。

创建
----

.. code-block:: rust

   let done = Event::new("done");
   done.name();   // "done"

通知
----

.. code-block:: rust

   done.notify();                              // 当前 delta 周期内生效
   done.notify_delayed(Time::from_ns(20.0));   // 20ns 后生效
   done.cancel();                              // 取消尚未生效的通知

在等待中使用
------------

.. code-block:: rust

   let m = Module::new("driver");
   m.thread("run", &[], move || {
       systemc_rs::wait(Time::from_ns(5.0));
       done.notify_delayed(Time::from_ns(10.0));
       if systemc_rs::wait_timeout(done, Time::from_ns(100.0)) {
           println!("done at {}", Simulator::time_stamp());
       }
   });

``wait_timeout`` 返回事件是否在超时前被触发。

作为进程的静态敏感表
--------------------

.. code-block:: rust

   let m = Module::new("reactor");
   m.method("react", &[some_signal.value_changed_event(), done], false, move || {
       // 任一事件触发时执行
   });

句柄语义
--------

* ``Event`` 是 ``Copy``，可以随意复制进多个闭包；
* 事件对象与仿真进程同生命周期，不提供显式释放；
* 由信号派生的事件（``value_changed_event`` / 边沿事件）由信号对象持有，
  不要试图取消信号自身的事件。
