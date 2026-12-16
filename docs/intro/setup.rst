安装
====

环境要求
--------

* Rust 1.70 或更新版本；
* C++17 编译器（``g++`` / ``clang++``）；
* SystemC 2.3.x 或 3.0.x 的开发文件（头文件 + 库）；
* 使用仓库内子仓构建 SystemC 时需要 CMake 3.16+ 与 Make/Ninja。

TLM-2.0 是 SystemC 的头文件实现，随开发文件一同提供，不需要额外链接库。

在 ``Cargo.toml`` 中加入依赖：

.. code-block:: toml

   [dependencies]
   systemc-rs = "0.1.0"

``systemc-rs`` 会以版本依赖引入 ``systemc-sys``；一般不需要直接依赖后者。
两者都发布在 crates.io：`systemc-rs <https://crates.io/crates/systemc-rs>`_、
`systemc-sys <https://crates.io/crates/systemc-sys>`_。

SystemC 的定位顺序
------------------

``systemc-sys`` 的构建脚本按以下顺序查找 SystemC：

1. **环境变量** ``SYSTEMC_HOME``

   .. code-block:: bash

      export SYSTEMC_HOME=/opt/systemc
      # 可选：非标准布局时单独指定
      export SYSTEMC_INCLUDE_DIR=$SYSTEMC_HOME/include
      export SYSTEMC_LIB_DIR=$SYSTEMC_HOME/lib

2. **仓库内子仓** ``third_party/systemc``

   在本仓库开发时，如果 ``third_party/systemc/CMakeLists.txt`` 存在，构建脚本会用
   CMake 现场编译静态库（``BUILD_SHARED_LIBS=OFF``、C++17、PIC）。首次构建需要
   几分钟，之后 cargo 会缓存结果。

3. **系统安装的 SystemC**

   通过 ``pkg-config systemc`` 定位。Debian/Ubuntu 可安装 ``libsystemc-dev``；
   此时 ``pkg-config --libs systemc`` 能给出库路径即可。

都找不到时会给出明确的构建错误，提示设置 ``SYSTEMC_HOME``。

预编译 SystemC 的兼容性
-----------------------

发行版仓库里的 SystemC 2.3.x 常用 C++98/C++11/C++14 构建，而绑定层统一以 C++17
编译。SystemC 会把编译器标准编码进 ``sc_api_version_*_cxx<标准>`` 符号名，两者
不一致会导致链接失败。因此绑定层定义了 ``SC_DISABLE_API_VERSION_CHECK``，并
提供 ``sc_main`` 占位实现（Rust 程序以 Rust 的 ``main`` 为入口）。

前提是 SystemC 库本身用 **C++11 或更新标准** 构建（``std::string`` 的 ABI 一致）。
若你的 SystemC 是更早的 C++98 构建，请改用子仓源码构建。

国内网络提示
------------

crates.io 的新版本在清华等镜像上存在同步延迟。若 ``cargo build`` 报
``no matching package named systemc-sys``，等镜像同步后执行：

.. code-block:: bash

   cargo update -p systemc-sys

或临时切换到官方稀疏索引。
