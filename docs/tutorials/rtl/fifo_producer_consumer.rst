FIFO 生产者/消费者与背压
========================

完整代码：``systemc-rs/examples/fifo_producer_consumer.rs``。

建模目标
--------

生产者每 1 ns 产生一个数据，消费者每 3 ns 处理一个数据，FIFO 容量为 2。
生产速度高于消费速度，因此生产者会被阻塞，这就是**背压**。

.. code-block:: rust
   :caption: examples/fifo_producer_consumer.rs

   use systemc_rs::{wait, Fifo, Module, Simulator, Time};

   fn main() {
       let fifo = Fifo::<u32>::new("fifo", 2);

       let producer = Module::new("producer");
       producer.thread("run", &[], {
           let fifo = fifo.clone();
           move || {
               for value in 0..5 {
                   fifo.write(value);       // 满了就阻塞
                   println!("{:>6}: produce {value}", Simulator::time_stamp());
                   wait(Time::from_ns(1.0));
               }
           }
       });

       let consumer = Module::new("consumer");
       consumer.thread("run", &[], move || {
           for _ in 0..5 {
               let value = fifo.read();     // 空了就阻塞
               println!("{:>6}: consume {value}", Simulator::time_stamp());
               wait(Time::from_ns(3.0));
           }
           Simulator::stop();
       });

       Simulator::run(Time::from_ns(50.0));
   }

.. note::

   ``Fifo`` 目前不实现 ``Clone``；示例中可直接把同一个 FIFO 移动进一个闭包，
   或用 ``std::rc::Rc`` 共享。多进程共享时推荐 ``Rc<Fifo<T>>``。

背压时序
--------

.. list-table::
   :header-rows: 1
   :widths: 18 40 42

   * - 时间
     - 生产者
     - 消费者
   * - 0 ns
     - 写入 0、1 后 FIFO 满
     - 读出 0，开始 3 ns 处理
   * - 2 ns
     - 写 2 阻塞
     - 处理中
   * - 3 ns
     - 消费者腾出空间后写入 2
     - 读出 1
   * - 6 ns 起
     - 每次只能在消费者读取后前进一步
     - 稳定地每 3 ns 消费一个

非阻塞变体
----------

如果不希望进程被挂起，可以改用轮询：

.. code-block:: rust

   loop {
       match fifo.nb_write(value) {
           true => break,                    // 写入成功
           false => wait(Time::from_ns(1.0)) // 稍后重试
       }
   }

.. list-table::
   :header-rows: 1
   :widths: 28 72

   * - 场景
     - 建议接口
   * - 真实的流水线握手
     - ``read`` / ``write`` 阻塞语义最接近硬件 ready/valid
   * - 监控器、轮询器
     - ``nb_read`` / ``nb_peek``
   * - 需要统计队列深度
     - ``num_available`` / ``num_free``，注意 update 时机
