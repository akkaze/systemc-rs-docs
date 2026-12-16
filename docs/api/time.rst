仿真时间
========

``Time`` 以飞秒（femtosecond）为内部单位的 64 位整数表示时间点或时间间隔。

构造
----

.. code-block:: rust

   Time::ZERO                    // 0 fs
   Time::from_fs(1)              // 1 fs
   Time::from_ps(500.0)          // 500 ps
   Time::from_ns(10.0)           // 10 ns
   Time::from_us(1.5)            // 1.5 us
   Time::from_ms(2.0)            // 2 ms
   Time::from_seconds(0.25)      // 250 ms

``from_*`` 系列接受浮点并按飞秒四舍五入；负值与非有限值会被钳为 0。

读取
----

.. code-block:: rust

   let t = Time::from_ns(10.0);
   t.as_fs();        // 10_000_000
   t.as_seconds();   // 1e-8
   format!("{t}");   // "10 ns"

``Display`` 会自动选择 ``s`` / ``ms`` / ``us`` / ``ns`` / ``ps`` / ``fs``
中能整除的最大单位。

运算与比较
----------

``Time`` 实现了 ``Add``、``Sub``、``PartialEq``、``Eq``、``Ord``、``Hash``，
运算结果饱和（不会上溢/下溢），因此可以安全地用于时间窗口计算：

.. code-block:: rust

   let next = Simulator::now() + Time::from_ns(20.0);
   if Simulator::now() >= next { /* ... */ }

精度说明
--------

* 内核的时间精度由 ``Simulator::set_time_resolution`` 决定，必须在创建任何
  时间对象之前设置；
* ``Time`` 以飞秒为统一单位，``u64`` 可精确表示到 2^53 fs（约 104 天）；
* 超大时间超出 ``f64`` 精度时会损失低位，正常仿真规模不会触及。
