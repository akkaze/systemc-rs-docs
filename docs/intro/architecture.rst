架构
====

分层
----

.. figure:: /_static/diagrams/architecture.svg
   :width: 100%
   :alt: systemc-rs 的分层架构

   从 Rust 用户模型到 SystemC 内核的调用路径；右侧虚线表示按层次名与既有 C++ 模型互操作。

为什么不直接用 bindgen
----------------------

SystemC 的可编程接口是 C++ 模板库（``sc_signal<T>``、``sc_in<T>`` 等），
bindgen 只能生成名字被 mangle 的符号，无法得到可用的 Rust API。因此：

* 用一层 ``extern "C"`` 门面把模板实例化成固定函数集；
* Rust 侧手写与头文件严格对应的 ``extern`` 声明；
* 类型擦除的 ``sysc_signal`` 基类配合模板实现，避免为每种类型重复定义句柄。

进程宿主
--------

SystemC 的 ``SC_METHOD`` / ``SC_THREAD`` 是宏，需要类成员函数。为了支持
“任意数量、运行期注册的 Rust 闭包”，每个回调都由一个独立的 ``sc_module``
子类实例承载：

.. code-block:: cpp

   struct sysc_method_host : sc_core::sc_module {
     SC_HAS_PROCESS(sysc_method_host);
     sysc_method_host(sc_core::sc_module_name name, sysc_fn fn, void* user,
                      const sysc_event* const* events, size_t count, bool dont_init)
         : sc_core::sc_module(name), fn_(fn), user_(user) {
       SC_METHOD(body);
       for (size_t i = 0; i < count; ++i) sensitive << *events[i];
       if (dont_init) dont_initialize();
     }
     void body() { fn_(user_); }
     sysc_fn fn_;
     void* user_;
   };

* 宿主模块名用 ``sc_gen_unique_name`` 保证唯一；
* 构造必须接收 ``sc_module_name``，否则 SystemC 会报 “module construction not
  properly completed”；
* 由于注册发生在模块构造函数之外，宿主在层次结构中位于顶层。功能与调度不受
  影响，层次名不体现父子关系。

回调与 panic
------------

Rust 闭包以薄指针（``*mut Box<dyn FnMut()>``）传给 C++，所有权保留在
``Module`` 内，保证进程运行期间闭包有效。

panic 不允许穿越 C++ 栈帧，因此回调入口使用 ``catch_unwind``；捕获后打印错误
并调用 ``sysc_stop()``，让仿真以“用户停止”的方式退出。

生命周期与所有权
----------------

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - 对象
     - 所有权
   * - 模块、信号、时钟、事件
     - C++ 侧 ``new`` 分配，与仿真进程同生命周期，Rust 不释放
   * - ``TraceFile``
     - Rust 持有，``Drop`` 时关闭 VCD
   * - 闭包
     - ``Module`` 持有，模块存活期间有效
   * - ``Time`` / ``Event``
     - 值类型 / 可复制句柄

构建期解析
----------

``build.rs`` 的决策流程：

.. figure:: /_static/diagrams/build_flow.svg
   :width: 92%
   :alt: SystemC 定位与 shim 构建流程

随后编译 ``shim/systemc_shim.cpp``（C++17 + ``SC_DISABLE_API_VERSION_CHECK``），
并输出链接参数（``-lsystemc``、``-lpthread``）。
