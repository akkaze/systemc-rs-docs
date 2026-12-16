API 参考
========

.. toctree::
   :maxdepth: 1

   time
   signal
   clock
   event
   module
   simulator
   trace
   channels
   process
   hierarchy
   tlm
   tlm1
   sys
   cheatsheet

本参考按模块组织。所有类型都位于 crate 根：

.. code-block:: rust

   use systemc_rs::{Clock, Event, Module, Signal, Simulator, Time, TraceFile};
