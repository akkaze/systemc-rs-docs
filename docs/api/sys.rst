底层绑定 systemc-sys
====================

``systemc-sys`` 只包含原始的 ``extern "C"`` 声明与 C++ 门面，不做 Rust 风格
抽象。除非需要扩展绑定，否则应使用 ``systemc-rs``。

API 文档
--------

完整函数列表见 `docs.rs/systemc-sys <https://docs.rs/systemc-sys>`_。

调用约定
--------

* 所有句柄都是不透明指针（``sysc_module`` / ``sysc_signal`` / ``sysc_clock`` /
  ``sysc_event`` / ``sysc_trace_file``）；
* 由 ``*_new`` 创建的对象归 C++ 侧所有，不提供释放函数；
* 回调类型为 ``Option<unsafe extern "C" fn(*mut c_void)>``；
* 时间统一用 ``(f64, sysc_time_unit)`` 传入，``sysc_time_unit`` 与
  ``sc_core::sc_time_unit`` 数值一致。

C++ 门面
--------

``shim/systemc_shim.{h,cpp}`` 负责：

1. 把类型擦除的信号句柄映射到 ``sc_signal<T>``；
2. 用独立的 ``sc_module`` 子类承载每个 Rust 回调，从而支持动态数量的进程；
3. 提供 ``sc_main`` 占位实现，兼容共享库版 SystemC；
4. 定义 ``SC_DISABLE_API_VERSION_CHECK``，兼容以旧标准编译的 SystemC。

构建变量
--------

.. list-table::
   :header-rows: 1
   :widths: 34 66

   * - 变量
     - 作用
   * - ``SYSTEMC_HOME``
     - SystemC 安装前缀
   * - ``SYSTEMC_INCLUDE_DIR``
     - 覆盖头文件目录
   * - ``SYSTEMC_LIB_DIR``
     - 覆盖库目录

查找顺序：``SYSTEMC_HOME`` → 仓库内 ``third_party/systemc`` → ``pkg-config systemc``。

扩展建议
--------

* 新增信号类型：在 shim 中加 ``sysc_signal_*`` 函数，再在 ``systemc-rs`` 的
  ``SignalValue`` 实现里接上；
* 新增内核能力（端口、TLM 等）：优先扩展现有句柄，避免引入第二套对象模型；
* 保持 ABI 只增不改：``-sys`` crate 的破坏性改动应当以主版本号体现。
