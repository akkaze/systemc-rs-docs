同步、事件组合与进程控制
========================

互斥与信号量
------------

.. code-block:: rust

   use systemc_rs::{Mutex, Semaphore};

   let mutex = Mutex::new("mutex");
   mutex.lock();          // SC_THREAD 中阻塞
   mutex.unlock();
   assert!(mutex.trylock());
   mutex.unlock();

   let semaphore = Semaphore::new("semaphore", 1);
   semaphore.wait();
   assert_eq!(semaphore.value(), 0);
   semaphore.post();
   assert!(semaphore.trywait());
   semaphore.post();

两者都是 SystemC 通道，必须在仿真开始前创建。

事件 and/or 列表
----------------

``sc_event_and_list`` 与 ``sc_event_or_list`` 对应 ``wait_all`` / ``wait_any``：

.. code-block:: rust

   use systemc_rs::{wait_all, wait_any, wait_any_timeout, Event, Time};

   let a = Event::new("a");
   let b = Event::new("b");

   wait_all(&[a, b]);                       // 两个事件都触发
   wait_any(&[a, b]);                       // 任一事件触发
   wait_any_timeout(&[a, b], Time::from_ns(20.0));

这些函数只能在 ``Module::thread`` 的回调中调用。

进程句柄
--------

``Process`` 对应 ``sc_process_handle``：

.. code-block:: rust

   use systemc_rs::Process;

   let current = Process::current();
   println!("current process = {}", current.name());
   current.suspend();
   current.resume();
   // current.kill(); current.reset();

动态进程（``sc_spawn``）
------------------------

.. code-block:: rust

   use systemc_rs::{spawn_thread, wait, Time};

   let child = spawn_thread("worker", || {
       // 动态线程体，可使用 wait 系列函数
   });

   wait(Time::from_ns(10.0));
   child.kill();

``spawn_thread`` 返回的 ``Process`` 持有回调所有权，因此闭包在进程运行期间始终
有效。与静态注册的线程一样，动态线程体返回即结束。
