层次结构与报告
==============

对象遍历
--------

``Object`` 对应 ``sc_object``，可以遍历 SystemC 的层次树：

.. code-block:: rust

   use systemc_rs::{find_object, top_level_objects};

   for object in top_level_objects() {
       println!("{} ({})", object.name(), object.kind());
       for child in object.children() {
           println!("  {}", child.name());
       }
   }

   if let Some(module) = find_object("logic") {
       println!("basename = {}", module.basename());
   }

``Object`` 提供 ``name`` / ``basename`` / ``kind`` / ``children`` / ``child_count``。
层次查询在 elaboration 之后最有意义。

.. figure:: /_static/diagrams/hierarchy_lookup.svg
   :width: 100%
   :alt: SystemC 对象树中的 cpp_mem.target 与 cpp_cpu.initiator

   完整层次名由各级 ``basename`` 拼接；互操作绑定也使用相同的路径规则。

报告
----

``sc_report`` 的四种级别都有对应函数：

.. code-block:: rust

   use systemc_rs::{report_error, report_fatal, report_info, report_warning};

   report_info("my-module", "informational message");
   report_warning("my-module", "warning message");
   report_error("my-module", "error message");
   report_fatal("my-module", "fatal message");

与 SystemC 一致，``report_error`` / ``report_fatal`` 可能按配置抛出异常或终止
仿真，请优先使用 ``info`` / ``warning`` 输出诊断信息。
