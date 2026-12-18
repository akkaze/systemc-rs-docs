概览
====

定位
----

``systemc-rs`` 不是把 SystemC 的 C++ 类逐个照搬到 Rust，而是围绕
“搭建模型 → 注册进程 → 推进仿真”这条主线，提供最小但完整的安全 API：

* 结构（信号、时钟、模块、进程）在第一次推进仿真之前建立；
* 进程回调是 Rust 闭包，可捕获信号句柄读写值；
* 时间、delta 周期、事件调度全部交给原生 SystemC 内核。

参考实现是同类的 Python 绑定 `pysystemc <https://pysystemc.readthedocs.io/en/latest/index.html>`_，
本项目的分层方式与之类似：底层绑定保持原样、高层封装贴近 Rust 习惯。

能力一览
--------

.. list-table::
   :header-rows: 1
   :widths: 26 74

   * - 能力
     - 说明
   * - 信号
     - ``bool``、``i32``、``u32``、``i64``、``u64``、``f32``、``f64``；支持初始值、读、写
   * - 边沿事件
     - ``bool`` 信号的 ``posedge_event`` / ``negedge_event``
   * - 时钟
     - 周期、占空比、起始时间、先正/负半周期
   * - 模块与进程
     - ``SC_METHOD``（可设静态敏感表、是否初始执行）与 ``SC_THREAD``（可 ``wait``）；可选 ``macros`` feature 提供模块构造、同步 ``#[thread]`` 与单拍 ``#[cthread]`` 属性宏
   * - 事件
     - 独立用户事件，立即或延时通知、取消
   * - 仿真控制
     - 定时推进、单 delta 推进、暂停、停止、查询当前时间与 delta 计数
   * - 波形
     - VCD 追踪（信号与时钟），``TraceFile`` 析构时关闭并刷新
   * - TLM-2.0
     - 套接字绑定、通用负载、``b_transport``、``nb_transport``、DMI、debug transport、引用计数；Rust 扩展、原生 ``tlm_extension<T>`` 映射与自定义协议
   * - 端口与通道
     - ``sc_in`` / ``sc_out`` / ``sc_inout`` 端口；``sc_fifo`` / ``tlm_fifo`` 阻塞与非阻塞 FIFO
   * - 同步与进程
     - ``sc_mutex``、``sc_semaphore``、事件 and/or 列表、进程句柄、``sc_spawn`` 动态进程
   * - 层次与报告
     - ``sc_object`` 遍历、``sc_find_object``、``sc_report`` 四种级别
   * - TLM-1 与时间解耦
     - analysis 发布/订阅、``tlm_quantumkeeper``
   * - 时间
     - 飞秒整数精度的 ``Time``，与 SystemC 时间单位互转

尚未覆盖
--------

* 定宽位向量与定点类型（``sc_uint`` / ``sc_int`` / ``sc_fixed`` / ``sc_bv``）；
* ``sc_export`` 导出与 ``sc_vector`` 向量化结构；
* 多周期 ``SC_CTHREAD`` 的线程式 ``wait`` 与复位重建语义（单拍同步宏已支持）；
* ``sc_report`` 自定义处理器与 ``sc_spawn`` 的 method 进程选项。

这些都在路线图中，接口会以增量方式加入，不破坏既有 API。
