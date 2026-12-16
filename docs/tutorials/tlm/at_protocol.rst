AT 四阶段握手
=============

完整代码：``systemc-rs/tests/tlm.rs`` 中的 ``at_four_phase_handshake``。

AT（Approximately Timed）把一次总线事务拆成请求与响应两段，每段都有开始和
结束，因此需要前向与后向两条路径。

四个阶段
--------

.. code-block:: text

   initiator                    target
      │  BEGIN_REQ  ──────────────►│  on_nb_transport_fw
      │  END_REQ    ◄──────────────│  on_nb_transport_bw（后向）
      │  BEGIN_RESP ◄──────────────│
      │  END_RESP   ──────────────►│

.. list-table::
   :header-rows: 1
   :widths: 20 25 55

   * - 阶段
     - 方向
     - 含义
   * - ``BeginReq``
     - 前向
     - 发起端发出请求
   * - ``EndReq``
     - 后向
     - 目标端接受请求完毕
   * - ``BeginResp``
     - 后向
     - 目标端发出响应
   * - ``EndResp``
     - 前向
     - 发起端确认响应

回调注册
--------

.. code-block:: rust

   target.on_nb_transport_fw(|txn: TransactionRef<'_>, phase, delay| {
       assert_eq!(phase, Phase::BeginReq);
       // 记录事务状态，必要时 txn.acquire()
       Sync::Accepted
   });

   initiator.on_nb_transport_bw(|txn: TransactionRef<'_>, phase, delay| {
       match phase {
           Phase::EndReq => { /* 请求已被接受 */ }
           Phase::BeginResp => { /* 读取响应 */ }
           _ => {}
       }
       Sync::Accepted
   });

前向调用
--------

.. code-block:: rust

   let mut phase = Phase::BeginReq;
   let mut delay = Time::ZERO;
   let sync = initiator.nb_transport_fw(&mut txn, &mut phase, &mut delay);

   match sync {
       Sync::Accepted => { /* 等待后向回调 */ }
       Sync::Updated { phase, delay } => { /* 目标端已推进状态 */ }
       Sync::Completed => { /* 事务已完成 */ }
   }

.. warning::

   AT 模型需要保存 ``TransactionRef`` 之外的自身状态；``TransactionRef`` 只是
   当前调用的借用视图，不能存到结构体里供下次回调使用。需要跨阶段保留负载时，
   请使用 ``acquire`` / ``release`` 管理引用计数，并把事务 ID 存在自己的状态机中。
