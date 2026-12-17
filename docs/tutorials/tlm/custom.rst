自定义 TLM 扩展与协议
=====================

本页展示两类扩展点：给通用负载附加类型化信息，以及使用独立于默认 GP 的
payload / phase 定义协议。

自定义扩展
----------

扩展类型只需要实现 ``Clone + 'static``。同一个 ``Transaction`` 可以携带多种扩展，
目标端通过 ``TransactionRef`` 使用相同类型读取：

.. code-block:: rust

   #[derive(Clone)]
   struct Burst {
       beats: u32,
   }

   #[derive(Clone)]
   struct Security {
       domain: u32,
   }

   let mut txn = Transaction::write(0x40, vec![1, 2, 3, 4]);
   txn.set_extension(Burst { beats: 4 });
   txn.set_extension(Security { domain: 7 });

   target.on_b_transport(|mut txn, _delay| {
       let burst = txn.extension::<Burst>().unwrap();
       let security = txn.extension::<Security>().unwrap();
       assert_eq!(burst.beats + security.domain, 11);

       txn.extension_mut::<Burst>().unwrap().beats = 8;
       assert!(txn.remove_extension::<Security>());
   });

扩展值由负载负责释放；GP 深拷贝时调用 ``Clone``。``set_extension`` 会替换同类型旧值，
``remove_extension`` 返回扩展是否存在。

实现边界：多个 Rust 扩展由一个已注册的 shim ``tlm_extension`` 容器承载，不会为每个
Rust 类型生成新的 C++ 静态 ``T::ID``。需要访问这些扩展的 C++ 代码必须通过 shim 的
key 接口适配，并约定值的 C 布局；既有 C++ 扩展类型不能自动与 Rust ``TypeId`` 互认。

原生 C++ 扩展
-------------

如果既有 C++ 模型要求 ``payload.get_extension<Security>()``，扩展类型必须在 C++
中定义，并实现原生的深拷贝契约：

.. code-block:: cpp

   class Security : public tlm::tlm_extension<Security> {
    public:
     uint32_t domain = 0;

     tlm::tlm_extension_base* clone() const override {
       auto* copy = new Security();
       copy->domain = domain;
       return copy;
     }

     void copy_from(const tlm_extension_base& base) override {
       domain = static_cast<const Security&>(base).domain;
     }
   };

当 C++ 适配函数拿到的是门面层的 ``sysc_tlm_payload*`` 时，包含
``systemc_tlm_extension.hpp``，用 ``sysc_shim::get_native_extension<Security>()`` /
``set_native_extension()`` 操作这个真实类型。下游构建脚本可通过
``DEP_SYSTEMC_SHIM_INCLUDE`` 取得头文件目录。替换旧扩展时仍须遵守 GP 的 memory
manager 与旧值释放规则。

这条路径使用真实的 ``Security::ID``，与上面的 Rust 容器是两种独立机制；不会让
``Transaction::set_extension(Security {...})`` 自动实例化 C++ 模板。完整的双向深拷贝、
替换、移除与释放测试见 ``systemc-rs/tests/tlm_extension.rs``。

映射给 Rust
~~~~~~~~~~~

C++ 适配函数返回扩展中 C 布局数据的借用指针，例如 ``&extension->domain``。不要把包含
虚表指针的 C++ 扩展对象整体强转为 Rust 结构体。Rust 侧声明相同布局，并用
``NativeExtension`` 关联该适配器：

.. code-block:: rust

   #[repr(C)]
   struct SecurityView {
       domain: u32,
   }

   extern "C" {
       fn security_domain(
           payload: *const systemc_sys::sysc_tlm_payload,
       ) -> *mut u32;
   }

   unsafe impl NativeExtension for SecurityView {
       unsafe fn get(
           payload: *const systemc_sys::sysc_tlm_payload,
       ) -> *mut Self {
           security_domain(payload) as *mut Self
       }
   }

   let domain = txn.native_extension::<SecurityView>().map(|ext| ext.domain);

``native_extension()`` / ``native_extension_mut()`` 也可用于 ``TransactionRef``。返回的
引用不拥有对象，不能越过负载或扩展的生命周期；可变视图直接写回 C++ 数据区域。原生
``clone()`` / ``copy_from()`` 继续负责 GP 深拷贝，Rust 不需要复制 C++ 对象。完整的
C++ 目标附加扩展、Rust 读取并写回示例见 ``systemc-rs/tests/interop.rs``。

自定义协议
----------

定义协议标记和 phase 常量：

.. code-block:: rust

   use systemc_rs::tlm::{
       CustomPhase, CustomProtocol, CustomTlmInitiator, CustomTlmTarget,
       CustomTransaction, Sync,
   };

   struct SecureBus;

   impl CustomProtocol for SecureBus {
       const ID: u32 = 0x5345_4355;
   }

   const BEGIN_SECURE_REQ: CustomPhase = CustomPhase::new(1);
   const END_SECURE_REQ: CustomPhase = CustomPhase::new(2);

目标端处理 LT 与 AT：

.. code-block:: rust

   let target = CustomTlmTarget::<SecureBus>::new("secure_target");

   target.on_b_transport(|mut txn, delay| {
       assert_eq!(txn.metadata(), 9);
       for byte in txn.data_mut() {
           *byte = byte.wrapping_add(1);
       }
       *delay = *delay + Time::from_ns(3.0);
   });

   target.on_nb_transport_fw(|_txn, phase, delay| {
       assert_eq!(*phase, BEGIN_SECURE_REQ);
       *phase = END_SECURE_REQ;
       *delay = *delay + Time::from_ns(2.0);
       Sync::Updated
   });

发起端使用同一个协议标记，否则无法通过 Rust 类型检查：

.. code-block:: rust

   let initiator = CustomTlmInitiator::<SecureBus>::new("secure_initiator");
   initiator.bind(&target);

   let mut txn = CustomTransaction::with_data(0x40, vec![1, 2, 3, 4]);
   txn.set_metadata(9);
   let mut delay = Time::ZERO;
   initiator.b_transport(&mut txn, &mut delay);

   let mut phase = BEGIN_SECURE_REQ;
   let sync = initiator.nb_transport_fw(&mut txn, &mut phase, &mut delay);

这里的 ``SecureBus`` 只是 shim 内置固定协议的 Rust 标记，不会按需生成新的 C++
traits。自定义 payload 包含地址、字节数据和 64 位 ``metadata``；phase 是 ``u32``，
具体语义由协议决定。C++ shim 使用独立的 payload / phase 模板类型实例化 socket，
不是默认 GP 的别名；原生 socket 的编译期类型检查仍由这一套固定 traits 完成。

``protocol_id`` 仅是 C ABI 边界的额外误绑定检查，不是原生 C++ 类型身份。已有 C++
自定义协议若采用其它 payload、phase 或 traits，必须在定义这些类型的 C++ 编译单元中
增加 socket 与负载适配，再把代理函数暴露给 Rust。

完整可运行测试见 ``systemc-rs/tests/tlm.rs`` 和 ``systemc-rs/tests/tlm_custom.rs``。
