开发与发布
==========

仓库
----

.. list-table::
   :header-rows: 1
   :widths: 28 36 36

   * - 仓库
     - 内容
     - 远程
   * - ``systemc-sys``
     - FFI 绑定、C++ 门面、SystemC 子仓
     - ``github.com/akkaze/systemc-sys``
   * - ``systemc-rs``
     - 高层安全封装、示例、集成测试
     - ``github.com/akkaze/systemc-rs``
   * - ``systemc-rs-docs``
     - 本文档站
     - ``github.com/akkaze/systemc-rs-docs``

两个 crate 不共用 workspace：它们有独立版本与发布节奏，``systemc-rs`` 以
crates.io 版本依赖 ``systemc-sys``。

本地构建
--------

.. code-block:: bash

   # 引入 SystemC 子仓（首次）
   git submodule update --init --recursive

   # 构建并运行示例
   cargo build
   cargo run --example counter

   # 集成测试（注意：一个进程只做一次完整仿真）
   cargo test

SystemC 的定位方式见 :doc:`setup`。

联合调试两个 crate
------------------

默认依赖来自 crates.io。需要同时修改绑定时，临时使用补丁，不要提交 path 依赖：

.. code-block:: toml

   # systemc-rs/Cargo.toml（仅本地）
   [patch.crates-io]
   systemc-sys = { path = "../systemc-sys" }

发布流程
--------

.. code-block:: bash

   # 1. 先发布底层绑定
   cd systemc-sys
   cargo publish --allow-dirty --registry crates-io

   # 2. 确认 crates.io 索引可查后再发布高层封装
   cd ../systemc-rs
   cargo publish --allow-dirty --registry crates-io

若本机把 crates-io 替换成了镜像，且镜像尚未同步新版本，可以切换到干净配置：

.. code-block:: bash

   cd /tmp
   CARGO_HOME=/tmp/cargo-home \
     cargo publish --allow-dirty --manifest-path ~/Codes/systemc-rs/Cargo.toml

（cargo 会从当前目录向上查找 ``.cargo/config.toml``，因此要在
``$HOME`` 之外执行。）

文档
----

.. code-block:: bash

   uv venv .venv --python 3.12
   uv pip install --python .venv/bin/python sphinx sphinx-rtd-theme
   .venv/bin/sphinx-build -b html docs docs/_build/html
