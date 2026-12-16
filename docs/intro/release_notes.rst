版本记录
========

0.3.0
-----

**RTL 覆盖扩展**

* ``Port<T>``：``sc_in`` / ``sc_out`` / ``sc_inout``，支持信号绑定与默认事件；
* ``Fifo<T>``：阻塞/非阻塞读写、peek、占用量查询（底层 ``tlm_fifo``）；
* ``Mutex`` / ``Semaphore`` 同步原语；
* ``wait_all`` / ``wait_any`` 及超时版本（事件 and/or 列表）；
* ``Process`` 与 ``spawn_thread``：进程句柄（suspend/resume/kill/reset）与动态进程；
* ``Object`` / ``top_level_objects`` / ``find_object`` 层次查询；
* ``report_info`` / ``report_warning`` / ``report_error`` / ``report_fatal``。

**TLM 覆盖扩展**

* ``tlm::TlmFifo``：TLM-1 put/get/peek 接口；
* ``AnalysisPort`` / ``AnalysisSubscriber``：analysis 发布/订阅；
* ``tlm::QuantumKeeper``：LT 时间解耦；
* ``TransactionRef::acquire`` / ``release`` / ``ref_count`` 负载引用计数。

**其他**

* 新增示例 ``rtl_ports``、``tlm1_analysis``，新增集成测试 ``tests/rtl.rs``、
  ``tests/tlm1.rs``；
* 修复端口/analysis 端口的宿主模块构造（``sc_module_name`` 生命周期）；
* 动态进程改用 ``sc_spawn`` 的 functor 形式，兼容 SystemC 2.3.x 与 3.0.x；
* README 拆分为英文 ``README.md`` 与中文 ``README.zh-CN.md``。

0.2.0
-----

**TLM-2.0 支持**

* ``tlm`` 模块：``TlmTarget`` / ``TlmInitiator`` 套接字封装与绑定；
* ``Transaction`` / ``TransactionRef``：通用负载（命令、地址、数据、字节使能、
  streaming width、响应状态）；
* 阻塞传输 ``b_transport``、非阻塞传输 ``nb_transport_fw`` / ``nb_transport_bw``；
* DMI：``get_direct_mem_ptr`` 授权与 ``invalidate_dmi`` 失效通知；
* Debug transport：``transport_dbg``；
* 全部回调带 panic 隔离；
* 新增示例 ``tlm_lt`` 与集成测试 ``tests/tlm.rs``。

**systemc-sys**

* 新增 TLM-2.0 的 C ABI：负载访问器、target/initiator 套接字、DMI 描述符；
* 兼容 SystemC 2.3.x 与 3.0.x 的 ``tlm_phase`` / ``tlm_dmi`` API 差异。

0.1.1
-----

**systemc-sys**

* 修复预编译 SystemC 2.x 的链接兼容性：定义
  ``SC_DISABLE_API_VERSION_CHECK``，兼容用 C++14 等旧标准构建的 SystemC
  （API 版本符号名包含编译器标准）；
* 提供 ``sc_main`` 占位实现，解决共享库版 SystemC 的未定义符号。

0.1.0
-----

首个版本，包含：

**systemc-sys**

* ``extern "C"`` 门面：模块、方法/线程进程、信号（7 种值类型）、时钟、事件、
  VCD 追踪、仿真控制；
* 构建脚本支持 ``SYSTEMC_HOME``、仓库内子仓 CMake 构建、``pkg-config`` 三种
  定位方式；
* 仓库内以 git submodule 引入 Accellera SystemC ``main``。

**systemc-rs**

* ``Time`` / ``Signal<T>`` / ``Clock`` / ``Event`` / ``Module`` / ``Simulator`` /
  ``TraceFile``；
* 线程等待函数 ``wait`` / ``wait_event`` / ``wait_timeout`` / ``wait_delta``；
* 回调 panic 隔离；
* 示例 ``hello``、``counter`` 与集成测试。
