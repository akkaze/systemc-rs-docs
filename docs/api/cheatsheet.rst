API 速查表
==========

按 SystemC 概念对照 Rust 接口，便于从 C++ 代码迁移。

时间与仿真控制
--------------

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - SystemC
     - systemc-rs
   * - ``sc_set_time_resolution``
     - ``Simulator::set_time_resolution(Time)``
   * - ``sc_start(t)``
     - ``Simulator::run(Time)``
   * - ``sc_start()`` （delta）
     - ``Simulator::run_delta()``
   * - ``sc_stop`` / ``sc_pause``
     - ``Simulator::stop()`` / ``Simulator::pause()``
   * - ``sc_time_stamp``
     - ``Simulator::time_stamp()``
   * - ``sc_delta_count``
     - ``Simulator::delta_count()``
   * - ``sc_is_running``
     - ``Simulator::is_running()``
   * - ``sc_version``
     - ``systemc_rs::version()``
   * - ``wait(t)`` / ``wait(n, SC_NS)``
     - ``wait(Time)`` / ``wait_timeout(&Event, Time)``
   * - ``wait(e)`` / ``wait(int)``
     - ``wait_event(&Event)`` / ``wait_delta(u32)``
   * - ``sc_event_and_list`` / ``sc_event_or_list``
     - ``wait_all`` / ``wait_any`` 及 ``*_timeout``

模块、进程与事件
----------------

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - SystemC
     - systemc-rs
   * - ``SC_MODULE`` + ``SC_METHOD``
     - ``Module::new`` + ``Module::method``
   * - ``SC_THREAD``
     - ``Module::thread``
   * - ``dont_initialize``
     - ``method(..., dont_initialize = true)``
   * - ``sensitive << e``
     - 敏感表切片 ``&[Event]``
   * - ``sc_event::notify``
     - ``Event::notify`` / ``notify_after``
   * - ``sc_event::cancel``
     - ``Event::cancel``
   * - ``sc_get_current_process_handle``
     - ``Process::current()``
   * - ``sc_spawn``
     - ``spawn_thread(name, closure)``
   * - ``suspend/resume/kill/reset``
     - ``Process::{suspend,resume,kill,reset}``

信号、端口与通道
----------------

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - SystemC
     - systemc-rs
   * - ``sc_signal<T>``
     - ``Signal<T>`` （``bool/i32/u32/i64/u64/f32/f64``）
   * - ``sc_clock``
     - ``Clock`` （period/duty/start/edge events）
   * - ``sc_in/sc_out/sc_inout``
     - ``Port::input/output/inout`` + ``bind``
   * - ``sc_fifo`` / ``tlm_fifo``
     - ``Fifo<T>`` / ``tlm::TlmFifo<T>``
   * - ``sc_mutex`` / ``sc_semaphore``
     - ``Mutex`` / ``Semaphore``
   * - ``sc_trace_file``
     - ``TraceFile::create_vcd`` + ``signal`` / ``clock``

TLM
---

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - SystemC
     - systemc-rs
   * - ``tlm_generic_payload``
     - ``Transaction`` / ``TransactionRef``
   * - ``tlm_initiator_socket`` / ``tlm_target_socket``
     - ``TlmInitiator`` / ``TlmTarget``
   * - ``b_transport``
     - ``TlmTarget::on_b_transport`` / ``TlmInitiator::b_transport``
   * - ``nb_transport_fw/bw``
     - ``on_nb_transport_fw/bw`` / ``nb_transport_fw``
   * - ``get_direct_mem_ptr`` / ``invalidate_direct_mem_ptr``
     - ``on_get_direct_mem_ptr`` / ``get_direct_mem_ptr`` / ``on_invalidate_dmi``
   * - ``transport_dbg``
     - ``on_transport_dbg`` / ``transport_dbg``
   * - ``acquire/release/get_ref_count``
     - ``TransactionRef::{acquire,release,ref_count}``
   * - ``tlm_analysis_port`` / ``tlm_analysis_if``
     - ``AnalysisPort`` / ``AnalysisSubscriber``
   * - ``tlm_utils::tlm_quantumkeeper``
     - ``tlm::QuantumKeeper``

与 C++ 模块互操作
-----------------

.. list-table::
   :header-rows: 1
   :widths: 42 58

   * - C++ 侧
     - systemc-rs
   * - ``sc_find_object`` + ``dynamic_cast``
     - 按层次名绑定，路径形如 ``"cpp_mem.target"``
   * - ``tlm_target_socket<>``
     - ``TlmInitiator::bind_external(path)``
   * - ``tlm_initiator_socket<>``
     - ``TlmTarget::bind_external(path)``
   * - ``sc_in<T>`` / ``sc_out<T>`` / ``sc_inout<T>``
     - ``Signal<T>::bind_external_port(path)``
   * - ``sc_signal<T>``
     - ``Port<T>::bind_external_signal(path)``
   * - ``sc_in<bool>`` 时钟端口
     - ``Clock::bind_external_port(path)``
   * - ``get_direct_mem_ptr`` / ``invalidate_dmi``
     - ``TlmInitiator::get_direct_mem_ptr`` / ``on_invalidate_dmi``
   * - ``transport_dbg``
     - ``TlmInitiator::transport_dbg`` / ``TlmTarget::on_transport_dbg``
   * - 绑定结果
     - ``BindStatus::{Ok,NotFound,WrongKind}``

层次与报告
----------

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - SystemC
     - systemc-rs
   * - ``sc_get_top_level_objects``
     - ``top_level_objects()``
   * - ``sc_find_object``
     - ``find_object(name)``
   * - ``sc_object::{name,basename,kind,get_child_objects}``
     - ``Object::{name,basename,kind,children,child_count}``
   * - ``SC_REPORT_INFO/WARNING/ERROR/FATAL``
     - ``report_info/report_warning/report_error/report_fatal``
