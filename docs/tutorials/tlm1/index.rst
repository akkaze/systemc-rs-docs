TLM-1 建模教程
==============

TLM-1 是比 TLM-2.0 更早的建模风格：没有套接字与传输阶段，核心是 analysis
发布/订阅和 FIFO 通道。它概念更简单，常用来搭建监控、覆盖率与事务级验证平台，
因此建议先于 TLM-2.0 阅读。

.. toctree::
   :maxdepth: 2

   analysis

.. list-table::
   :header-rows: 1
   :widths: 26 74

   * - 主题
     - 覆盖点
   * - :doc:`analysis`
     - analysis 端口、订阅者生命周期、多订阅者、与 TLM-2.0 的差异
   * - :doc:`../tlm/lt_memory`
     - 后续阅读：TLM-2.0 LT 传输与 quantum keeper 时间解耦

TLM-1 与 TLM-2.0 的定位
-----------------------

.. list-table::
   :header-rows: 1
   :widths: 18 36 46

   * - 维度
     - TLM-1
     - TLM-2.0
   * - 接口
     - ``tlm_analysis_if``、``tlm_fifo``
     - ``tlm_initiator_socket`` / ``tlm_target_socket``
   * - 时序
     - 完全非时序
     - LT 近似时序、AT 近似时序
   * - 典型用途
     - 监控、日志、覆盖率
     - 总线事务、内存模型、DMI
