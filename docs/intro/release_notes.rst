版本记录
========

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
