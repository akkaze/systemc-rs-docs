RTL 建模教程
============

从单个时序模块到多级流水线，再到带背压的生产者/消费者结构。

.. toctree::
   :maxdepth: 2

   counter
   pipeline
   fifo_producer_consumer

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - 教程
     - 覆盖点
   * - :doc:`counter`
     - 时钟、复位、静态敏感表、VCD 波形、分段推进
   * - :doc:`pipeline`
     - 端口互连、多级时序级、流水线延迟分析
   * - :doc:`fifo_producer_consumer`
     - FIFO 阻塞/非阻塞、背压、线程间握手
