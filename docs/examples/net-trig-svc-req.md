# Network Triggered Service Request Procedure: structured explanation

**Release:** all indexed releases · **Model:** qwen3:4b-instruct-2507-q4_K_M · **Generated:** 2026-11-28 20:25

> Each section covers one layer of the 3GPP procedure layout. Statements cite the numbered sources at the end. This text is machine-generated: check it against the cited clauses before relying on it.

## Layout coverage

| Section | Layer | Applicability | Status |
|---|---|---|---|
| 1.1 | access stratum procedure (radio access procedure) > physical layer access setup and MAC setup procedures | Always | Explained |
| 1.2 | access stratum procedure (radio access procedure) > RAN layer 2 procedures | Always | Not found in the retrieved text |
| 1.3 | access stratum procedure (radio access procedure) > RRC procedures | Always | Explained |
| 1.4 | access stratum procedure (radio access procedure) > RAN to core interface procedure | Always | Explained |
| 1.5 | access stratum procedure (radio access procedure) > CU-DU Split NGRAN Procedures | Always | Not found in the retrieved text |
| 2.1.1 | non access stratum procedure > mobility management procedure > access and authentication | Always | Not found in the retrieved text |
| 2.1.2 | non access stratum procedure > mobility management procedure > registration | Always | Not found in the retrieved text |
| 2.1.3 | non access stratum procedure > mobility management procedure > mobility | Always | Explained |
| 2.1.4 | non access stratum procedure > mobility management procedure > event exposure | Always | Not found in the retrieved text |
| 2.2.1.1 | non access stratum procedure > session management procedures > control path > session setup | Always | Explained |
| 2.2.1.2 | non access stratum procedure > session management procedures > control path > session policy | Always | Explained |
| 2.2.1.3 | non access stratum procedure > session management procedures > control path > event exposure | Always | Not found in the retrieved text |
| 2.2.2.1 | non access stratum procedure > session management procedures > data path > GTPU tunnel setup | Always | Explained |
| 2.2.2.2 | non access stratum procedure > session management procedures > data path > QoS | Always | Not found in the retrieved text |
| 2.2.2.3 | non access stratum procedure > session management procedures > data path > policy enforcement | Always | Not found in the retrieved text |
| 2.3 | non access stratum procedure > 5G core network service interfaces | Always | Not found in the retrieved text |
| 3.1 | service layer procedure > ims service layer procedures | **Not applicable** | Not applicable |
| 3.2 | service layer procedure > Location procedures | **Applicable** | Explained |
| 4 | operations and management layer procedures | **Not applicable** | Not applicable |
| 5 | charging procedures | **Not applicable** | Not applicable |
| 6 | legal intercept procedures | **Not applicable** | Not applicable |

_Applicability: "Always" layers take part in every system procedure; the others are selectively applicable and are decided per procedure from the retrieved specifications._

_"Not applicable" means the indexed specifications do not show the layer taking part. A layer defined mainly in specifications that are not indexed (for example charging in TS 32.255, lawful interception in TS 33.127 and TS 33.128) can be reported as not applicable although it applies. Index those specifications and map them to the layer to decide it properly._

## Selectively applicable layers

- **3.1 Ims service layer procedures:** **Not applicable, according to the indexed specifications.** The sources describe the handling of UE-originating requests and the S-CSCF's role in filtering and routing based on initial filter criteria, but do not mention any mechanism or layer related to a "Network Triggered Service Request Procedure" involving the IMS service layer procedures.
- **3.2 Location procedures:** **Applicable to this procedure.** The "Location procedures" layer is used in the Network Triggered Service Request Procedure to establish a signalling connection with the UE when the UE is in CM IDLE state, as defined in clause 4.2.3.3 of TS 23.502 , and to request the current location of the UE via the Nlmf_Location_DetermineLocation service operation, as described in [1] and [2].
- **4 Operations and management layer procedures:** **Not applicable, according to the indexed specifications.** The sources do not describe any role for the operations and management layer procedures in the Network Triggered Service Request Procedure, as the referenced documents relate to QoS parameters, interface definitions, and SMS over NAS measurements, none of which pertain to the triggering or execution of service requests.
- **5 Charging procedures:** **Not applicable, according to the indexed specifications.** The sources describe charging procedures related to quota creation, notification, and release of charging sessions, but none of them link these to the "Network Triggered Service Request Procedure" or indicate that charging procedures are triggered, used, or relied upon in this specific procedure.
- **6 Legal intercept procedures:** **Not applicable, according to the indexed specifications.** no text in the mapped specifications relates this layer to the procedure (nearest distance 1.02)

## 1 Access stratum procedure (radio access procedure)

### 1.1 Physical layer access setup and MAC setup procedures

**Purpose.** This layer establishes random access by configuring and initiating the transmission of a preamble on the PRACH, and manages the associated parameters and resources for the random access procedure in response to specific events. It ensures the UE can access the network by selecting appropriate random access resources and initializing parameters based on network configuration and UE capabilities. [3][4][5][6][5]

**Network functions and interfaces.** The MAC entity performs the procedure in response to a PDCCH order or an RRC request, and the procedure is initiated by the MAC entity itself or by RRC. No reference points or services are specified in the interface map. [5]

**Message flow.**  

**Mechanisms.** The random access procedure is initiated by a PDCCH order or by the MAC entity itself, and the UE selects a set of random access resources based on configuration and conditions. The procedure is governed by a single ongoing random access procedure in the MAC entity, and if a new procedure is triggered while one is ongoing, the UE implementation decides whether to continue or start a new one. [5][6] The selection of random access resources is based on the configuration of PRACH occasions, power parameters, and thresholds, and the RA type (4-step or 2-step) is determined by network configuration and RSRP thresholds. [5] The procedure supports both contention-based and contention-free random access, with dedicated resources assigned for CFRA in specific cases. [4][5]

**Key parameters and conditions.**  
- ra-PreambleIndex: conditional; used only if explicitly provided by PDCCH and not equal to 0b000000. [5]  
- prach-ConfigurationIndex: mandatory; defines the PRACH occasions for preamble transmission. [5]  
- rsrp-ThresholdSSB: conditional; used for SSB selection in beam failure recovery or when RSRP threshold is configured. [5]  
- rsrp-ThresholdCSI-RS: conditional; equal to rsrp-ThresholdSSB in beam failure recovery. [5]  
- msgA-RSRP-ThresholdSSB: conditional; used for SSB selection in 2-step RA type. [5]  
- PCMAX: mandatory; set to the configured transmitted power of the serving cell. [6]  
- ra-ResponseWindowSize: mandatory; defines the window for receiving random access response. [6]  
- mac-ContentionResolutionTimer: mandatory; per enhanced coverage level, for SpCell only. [6]  
- powerRampingStep: mandatory; defines power ramping factor. [6]  
- preambleTransMax-CE: mandatory; maximum number of preamble transmissions. [6]  
- preambleInitialReceivedTargetPower: mandatory; initial power for preamble transmission. [6]  
- DELTA_PREAMBLE: mandatory; preamble format based offset. [6]  
- ra-CFRA-Config: conditional; used for NB-IoT, BL UEs, or enhanced coverage UEs. [6]  

**Specifications.** Stage 2: TS 38.300 [4], TS 38.321 [5][5]; Stage 3: TS 38.321 [5][5]. [5][6][5]

**Release and implementation notes.** For NB-IoT, the random access procedure is performed on the anchor carrier or a non-anchor carrier based on system information. The network does not configure CFRA resources for both 4-step and 2-step RA types simultaneously for a Bandwidth Part. CFRA with 2-step RA type is only supported for handover. The RA type selection depends on RSRP thresholds and whether CFRA resources are configured. [3][4][6][5] The UE implementation decides whether to continue or start a new random access procedure if one is already ongoing. [5][6] For beam failure recovery, the RSRP thresholds are taken from BeamFailureRecoveryConfig IE. [5] The procedure is performed on a PSCell for SCG when initiated for time alignment. [3] The RA procedure on an SCell or LTM candidate cell is only initiated by a PDCCH order with ra-PreambleIndex different from 0b000000. [5] The backoff parameter is set to 0 ms initially. [6] The RN suspends any current RN subframe configuration during the procedure and resumes it upon successful completion. [3] The procedure supports both 4-step and 2-step RA types, with selection based on configuration and RSRP thresholds. [4][5] For EDT, the Contention Resolution Timer is configured per enhanced coverage level. [6] The procedure is initiated for events such as initial access, RRC re-establishment, data arrival, handover, and positioning. [3][4] The selection of the SUL or NUL carrier is based on the RSRP of the downlink pathloss reference. [5] The BWP operation is performed as specified in clause 5.15, except

_Check: 1 line(s) removed; unverified terms: ra-PreambleIndex, prach-ConfigurationIndex, prach-ConfigurationPeriodScaling-IAB, prach-ConfigurationFrameOffset-IAB, prach-ConfigurationSOffset-IAB, msgA-PRACH-ConfigurationIndex, preambleReceivedTargetPower, msgA-PreambleReceivedTargetPower, rsrp-ThresholdSSB, rsrp-ThresholdCSI-RS, msgA-RSRP-ThresholdSSB, PCMAX, ra-ResponseWindowSize, mac-ContentionResolutionTimer, powerRampingStep, preambleTransMax-CE, preambleInitialReceivedTargetPower, DELTA_PREAMBLE, ra-CFRA-Config (not found in the sources)._

_Search terms (curated): paging occasion and paging frame; PDCCH with P-RNTI for paging; PCH reception; random access procedure; paging early indication._

### 1.2 RAN layer 2 procedures

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 36.300 v18.8.0; TS 38.300 v18.11.0; TS 36.314 v18.0.0; TS 36.322 v18.0.0; TS 36.323 v18.0.0; TS 37.324 v18.0.0; TS 38.314 v18.0.0; TS 38.322 v18.2.0; TS 38.323 v18.5.0. Search terms (suggested by the model): RRC Connection Setup; RRC Connection Reconfiguration; RRC Connection Release; Service Request; RRC Setup Response. Note: the retrieved text does not describe this layer for the procedure.

### 1.3 RRC procedures

**Purpose.** The RRC procedures layer in the Network Triggered Service Request Procedure enables the UE to resume an RRC connection from the RRC_INACTIVE state when triggered by network-initiated events such as downlink data delivery or signalling, by facilitating paging and subsequent RRC connection setup. [7]

**Network functions and interfaces.** The procedure involves the AMF (acting as the producer) and the gNB (acting as the consumer) via the N2 NGAP interface, where the AMF sends RAN Paging Request to trigger paging in the RNA, and the gNB performs the paging operation using the I-RNTI. [7]

**Message flow.**  
1. AMF -> gNB: RAN Paging Request (with RNA, Paging Attempt Count, Intended Number of Paging Attempts, Next Paging Area Scope) [7]  
2. gNB -> UE: Paging message (with I-RNTI, Paging Attempt Count, Intended Number of Paging Attempts, Next Paging Area Scope) [8]  
3. UE -> AMF: RRCSetupRequest (via SRB0, CCCH, TM RLC-SAP) [9]  
4. AMF -> gNB: RRCSetup (via SRB0, CCCH, TM RLC-SAP) [10]  
5. gNB -> UE: RRCSetupComplete (with dedicatedNAS-Message, selectedPLMN-Identity, registeredAMF, s-NSSAI-List, ng-5G-S-TMSI-Value) [11]

**Mechanisms.** The procedure relies on RAN paging to trigger UE resumption from RRC_INACTIVE, using the I-RNTI to identify the UE in the RNA. Paging is performed either within the last serving gNB’s cells or extended via XnAP RAN Paging to neighbour gNBs if the RNA includes their cells. Upon successful paging, the UE initiates an RRCSetupRequest to request RRC connection setup, which is responded to by the network with an RRCSetup message establishing SRB1. The RRCSetupComplete message is then sent to confirm the successful resumption and includes dedicated NAS messages and UE context information. [7][9][10][11] This mechanism ensures that the UE can be efficiently woken up and reconnected to the network when network-triggered services are required.  

**Key parameters and conditions.**  
- I-RNTI: mandatory; used to identify the UE in the paging message. [7]  
- RNA: mandatory; defines the area where paging occurs. [7]  
- Paging Attempt Count: mandatory; incremented at each paging attempt; reset if UE transitions to CM-CONNECTED. [8]  
- Next Paging Area Scope: optional; indicates whether the paging area will be modified in the next attempt. [8]  
- eDRX cycle > 10.24 seconds: conditional; if true, the AMF may trigger MT Communication Handling and paging is performed based on DL data or signalling. [7]  

**Specifications.** Stage 2 TS 38.300 v18.11.0 (Rel-18) §9.2.2.1, §9.2.2.4.2, §9.2.5; Stage 3 TS 38.331 v18.11.0 (Rel-18) §9.2.2.4.1, §9.2.2.4.2, §9.2.5. [7][12][8]

**Release and implementation notes.** The procedure is defined for all indexed releases and includes implementation flexibility in paging optimization and subgrouping, where the AMF may provide paging attempt information and the gNB may perform XnAP RAN Paging to neighbour gNBs if the RNA includes their cells. The use of subgrouping for power saving is optional and depends on network and UE support, with subgrouping support broadcasted in system information. [7][8]

_Search terms (curated): Paging message and PagingRecord; RRCSetupRequest; RRCSetup; RRCSetupComplete dedicatedNAS-Message; RAN paging for RRC_INACTIVE; discontinuous reception for paging._

### 1.4 RAN to core interface procedure

**Purpose.** The RAN to core interface procedure in the Network Triggered Service Request Procedure establishes the initial UE context at the NG-RAN node and enables the delivery of NAS messages from the core network to the UE, facilitating the transition from idle to active state. It supports the setup of UE context including security, capabilities, and RAN-specific information, and may piggyback NAS messages as part of the initial context setup. [13][14][15]

**Network functions and interfaces.** The procedure involves the AMF (Access and Mobility Management Function) and the NG-RAN node (eNB or gNB), communicating via the N1 interface (NGAP) for RAN to core signalling. The AMF initiates the procedure if a UE-associated logical NG-connection exists or if it receives the RAN UE NGAP ID IE in an INITIAL UE MESSAGE message. [15]

**Message flow.**  
1. AMF -> NG-RAN node: INITIAL CONTEXT SETUP REQUEST (including UE context, E-RAB context, and NAS messages as NAS-PDU IE) [16]  
2. NG-RAN node -> AMF: INITIAL CONTEXT SETUP RESPONSE (indicating success or failure) [16]  

**Mechanisms.** The procedure relies on the Initial Context Setup function to establish the necessary UE context at the NG-RAN node, including E-RAB context, security key, and UE capabilities. This enables the NG-RAN node to perform RRC signalling to the UE and deliver NAS messages via the RRC interface. The Initial Context Setup procedure may piggyback NAS messages, ensuring in-sequence delivery as per the order of reception from the NAS layer. [13][14][16] The NG-RAN node uses the RRC connection setup to deliver the NAS messages via the RRC message, maintaining the same order as in the INITIAL CONTEXT SETUP REQUEST message. [16]

**Key parameters and conditions.**  
- UE Context (e.g. security context, roaming and access restrictions, UE capability information): mandatory; includes UE S1 signalling connection ID, CN assistance information, etc. [13][16]  
- E-RAB context (Serving GW TEID, QoS information, Correlation ID): mandatory; includes L-GW TEID or GRE key in case of LIPA support or SIPTO@LN. [16]  
- NAS messages: optional; may be piggy-backed in the INITIAL CONTEXT SETUP REQUEST message; must be delivered in the same order as received in the NAS layer. [16]  
- CN assistance information: optional; used during inter-eNB mobility. [16]  

**Specifications.** Stage 2 TS 36.300 v18.8.0 §19.2.1.3 and §19.2.2.3; Stage 3 TS 38.413 v18.11.0 §8.3.1.1 and §8.6.2.1. [13][14][16][15][17]

**Release and implementation notes.** The procedure is defined in Release 18. In case of failure, both implicit and explicit release of UE context are allowed, with the eNB ensuring no hanging resources remain. The order of NAS messages in the RRC message must match that in the INITIAL CONTEXT SETUP REQUEST message. [16] The AMF may trigger the procedure for all NAS procedures or on a per-NAS procedure basis based on operator configuration. [15] The use of specific IE fields (e.g., GW Transport Layer Address, LHN ID, MME Group ID) is conditional on support and defined in other 3GPP specifications. [17]

_Search terms (curated): NGAP Paging procedure; Initial UE Message carrying NAS-PDU; Initial Context Setup; recommended cells for paging._

### 1.5 CU-DU Split NGRAN Procedures

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 36.300 v18.8.0; TS 38.300 v18.11.0; TS 37.482 v18.1.0; TS 37.483 v18.6.0; TS 38.401 v18.7.0; TS 38.472 v18.1.0; TS 38.473 v18.11.0; TS 38.474 v18.0.0. Search terms (suggested by the model): CU-DU Split NGRAN Procedures: Network Triggered Service Request Procedure; Service Request (NR); RRC Setup Request; N2 Interface Message; N26 Interface Message. Note: the retrieved text does not describe this layer for the procedure.

## 2 Non access stratum procedure

### 2.1 Mobility management procedure

#### 2.1.1 Access and authentication

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.501 v18.12.0 §5.10; TS 23.501 v18.12.0 §5.2; TS 23.502 v18.14.0 §4.2.9; TS 23.502 v18.14.0 §4.6; TS 23.502 v18.14.0 §4.7; TS 24.301 v18.9.0; TS 24.302 v18.7.0; TS 24.501 v18.14.0 §4.4; TS 24.501 v18.14.0 §5.4.1; TS 24.501 v18.14.0 §5.4.2; TS 24.501 v18.14.0 §5.4.3; TS 24.502 v18.8.0; TS 29.273 v18.6.0; TS 29.503 v18.13.0; TS 29.509 v18.6.0; TS 29.511 v18.3.0; TS 33.401 v18.3.0; TS 33.402 v18.1.0; TS 33.501 v18.12.0; TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0. Search terms (suggested by the model): 3GPP TS 38.331; 3GPP TS 38.332; 3GPP TS 38.333; 3GPP TS 38.334; 3GPP TS 3-38.335. Note: the retrieved text does not describe this layer for the procedure.

#### 2.1.2 Registration

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0; TS 23.272 v18.0.0; TS 23.316 v18.7.0; TS 23.402 v18.3.0; TS 23.501 v18.12.0 §5.3.2; TS 23.501 v18.12.0 §5.3.3; TS 23.502 v18.14.0 §4.12.2; TS 23.502 v18.14.0 §4.2.2; TS 24.301 v18.9.0; TS 24.302 v18.7.0; TS 24.501 v18.14.0 §5.5; TS 24.502 v18.8.0; TS 29.273 v18.6.0; TS 29.503 v18.13.0; TS 29.507 v18.8.0; TS 29.518 v18.15.0; TS 36.413 v18.4.0; TS 38.413 v18.11.0. Search terms (suggested by the model): Registration Procedure; Registration Request; Registration Accept; Registration Update; Network Initiated Service Request. Note: the retrieved text does not describe this layer for the procedure.

#### 2.1.3 Mobility

**Purpose.** The mobility layer in the Network Triggered Service Request Procedure is responsible for initiating paging of the UE when the network needs to deliver downlink signalling or user data to a UE in 5GMM-IDLE mode over 3GPP access. It ensures the UE is brought from CM-IDLE to CM-CONNECTED to establish a NAS connection and enable service delivery. [18]

**Network functions and interfaces.** The AMF initiates the procedure and interacts with the UE via the N1 NAS interface. The AMF uses the Namf_Communication_N1N2MessageTransfer service operation to trigger the service request. [19]

**Message flow.**  
1. AMF -> UE: Paging Request (via N1 NAS) ([19])  
2. UE -> AMF: SERVICE REQUEST message ([20])  

**Mechanisms.** The mobility layer relies on the paging procedure initiated by the AMF to trigger the UE from CM-IDLE to CM-CONNECTED. This paging is triggered when the network has downlink signalling or user data pending for a UE in 5GMM-IDLE mode, and there is no paging restriction applied. The paging mechanism ensures the UE is activated to receive the service request message. [18] The SERVICE REQUEST message from the UE is the response to this activation, initiating the NAS connection setup. [20]

**Key parameters and conditions.**  
- Paging restriction type: conditional; set to "All paging is restricted", "All paging is restricted except for voice service", "All paging is restricted except for specified PDU session(s)", or "All paging is restricted except for voice service and specified PDU session(s)" — determines whether paging is allowed based on the pending data type or PDU session. [18]  
- Service type in SERVICE REQUEST message: mandatory; set to "signalling" or "mobile terminated services" depending on context. [21]  
- Uplink data status IE: conditional; included only if the UE has pending user data for active PDU sessions, and the S-NSSAI is allowed in the UE's allowed or partially allowed NSSAI list. [21]  

**Specifications.** Stage 2 TS 23.502 v18.14.0 (Rel-18) §4.2.3.3 and Stage 3 TS 24.501 v18.14.0 (Rel-18) §5.6.2.2.1. [18][19]

**Release and implementation notes.** The procedure applies to all indexed releases. The handling of paging restrictions and the conditions under which paging is allowed are defined in the specification, but the implementation of the exact conditions for PDU session inclusion in the Uplink data status IE is left to implementation. [21] The network may initiate the procedure over 3GPP access even when the UE is in non-3GPP access, if simultaneously registered over both accesses. [19]

_Search terms (curated): SERVICE REQUEST message; 5GMM paging procedure; CM-IDLE to CM-CONNECTED; Service Accept._

#### 2.1.4 Event exposure

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0; TS 29.517 v18.11.0. Search terms (suggested by the model): Event Exposure Trigger; Mobility Management Procedure; Service Request Trigger; Network Initiated Service Request; UE Context Update. Note: the retrieved text does not describe this layer for the procedure.

### 2.2 Session management procedures

#### 2.2.1 Control path

##### 2.2.1.1 Session setup

**Purpose.** This layer enables the activation of the user plane connection for a PDU session by the SMF upon a network-triggered service request, establishing a N3 tunnel between the 5G-AN and UPF. It ensures the user plane resources are set up as part of the session setup process when the UE is in CM-CONNECTED mode. [22]

**Network functions and interfaces.** The AMF (as NF Service Consumer) sends a request to the SMF via the N11 Namf_Communication interface, which is used to transfer N2 SM information to the 5G-AN. The SMF then uses the Nsmf_PDUSession service operation to manage the PDU session context. [23][24]

**Message flow.**  

**Mechanisms.** The procedure relies on the N1N2MessageTransfer mechanism to transfer N2 SM information from the SMF to the AMF, which is then used to request the 5G-AN to assign resources for the PDU session. This mechanism enables the establishment of the N3 tunnel between the 5G-AN and UPF. The [unverified: Nsmf_PDUSession_UpdateSMContext] service operation is used to update the SM context with the new user plane connection state and associated N2 SM information, ensuring the SMF maintains accurate session state. [23]

**Key parameters and conditions.**  
- upCnxState: mandatory; set to ACTIVATING during activation of user plane connection; must be updated if the PDU session is already activated, in which case the SMF deletes N3 tunnel information and updates the UPF accordingly [22]  
- N2 SM information: mandatory; includes transport layer address and tunnel endpoint for uplink termination point; required to request 5G-AN to assign resources [22]  
- n3gPathSwitchExecutionInd IE: conditional; included only if the AMF receives the indication "Non-3GPP access path switching while using old AN resources" and the SMF supports non-3GPP path switching [22]  
- "MO Exception Data Counter": conditional; included only if the UE accessed the network using "MO exception data" RRC establishment cause [22]

**Specifications.** Stage 2 TS 23.502 [25] §5.2.2.3.2.2 and §5.2.2.3.2.1; Stage 3 TS 29.502 [25] §5.2.2.3.2.1 and §5.2.2.3.2.2; Stage 3 TS 29.518 [25] §A.2 Namf_Communication API. [22][25][23][24]

**Release and implementation notes.** The procedure applies to all indexed releases of 5G; the activation of user plane connection is required for always-on PDU sessions during transitions from CM-IDLE to CM-CONNECTED mode, and the SMF must reactivate such sessions when the UE enters the NS-AoS of the S-NSSAI. [26]

_Check: 2 line(s) removed; unverified terms: Nsmf_PDUSession_UpdateSMContext, N1N2MessageTransfer request with N2 SM Information, Nsmf_PDUSession_UpdateSMContext service operation response with upCnxState set to ACTIVATING (not found in the sources)._

_Search terms (curated): Namf_Communication_N1N2MessageTransfer; user plane activation of PDU sessions; Nsmf_PDUSession_UpdateSMContext._

##### 2.2.1.2 Session policy

**Purpose.** The session policy layer in the Network Triggered Service Request Procedure enables the SMF to request policy updates from the PCF when a policy control trigger condition is met, and receives policy decisions such as session rules, PCC rules, and QoS decisions in response. It facilitates dynamic policy enforcement based on trigger events or errors. [27]

**Network functions and interfaces.** The SMF (Network Function) initiates the procedure by invoking the Npcf_SMPolicyControl_Update service operation to the PCF (Network Function) via the N7 interface using the Npcf_SMPolicyControl service. [28]

**Message flow.**  
1. SMF -> PCF: Npcf_SMPolicyControl_Update (<key parameters>) [29]  

**Mechanisms.** The procedure relies on the Npcf_SMPolicyControl_Update service operation to request policy updates when a trigger condition is met or a PCC rule error occurs. The PCF responds with policy decisions encoded in the SmPolicyDecision data structure, which may include session rules, PCC rules, QoS decisions, and traffic control decisions. These policy decisions are used to configure session management policies for the PDU session. [30][29]

**Key parameters and conditions.**  
- SmPolicyUpdateContextData: optional; may include IPv4 address domain identity in the "ipDomain" attribute. [29]  
- vplmnOffloadInfos or vplmnDlAmbr: optional; provided if the HR-SBO feature is supported and new VPLMN offloading policy information is received. [29]  
- PCC rule error: conditional; if reported, triggers a policy update request. [29]  
- Trigger event coherence: conditional; if the session information after a trigger is incoherent with previous session information, the request is rejected. [29]  

**Specifications.** Stage 2 TS 23.502; Stage 3 TS 29.512 §4.2.1, §4.2.2, §4.2.4.1, §4.2.4.2, §4.2.6.1. [27][28][29]

**Release and implementation notes.** In this release, network slice usage control information provisioning/update/removal by the PCF is not supported in roaming scenarios. The PCF may reject requests due to incoherent session information, conflicting packet filters, or rejected traffic mapping filters, and must send appropriate HTTP error responses with cause codes. [29]

_Search terms (suggested by the model): Session-Initiation-Request; Session-Modification-Request; Session-Release-Request; Session-Description-Information; Policy-and- Charging- Control-Information._

##### 2.2.1.3 Event exposure

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 29.508 v18.11.0; TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0. Search terms (suggested by the model): Event Exposure Request; Event Exposure Response; Service Request; Session Management Information; Service Request Acknowledge. Note: the retrieved text does not describe this layer for the procedure.

#### 2.2.2 Data path

##### 2.2.2.1 GTPU tunnel setup

**Purpose.** The GTPU tunnel setup layer enables the forwarding of downlink data from the (R)AN to the UPF by establishing data forwarding tunnels over the N3 interface, ensuring that buffered downlink packets are transferred between UPFs when the PDU Session is reactivated or when the UP connection state changes. This layer supports continuity of data delivery during mobility and session state transitions. [31]

**Network functions and interfaces.** The UPF and the SMF are involved, with the SMF instructing the UPF to manage buffering and tunneling via the N4 interface. The UPF manages the data forwarding tunnel over the N3 interface between itself and the PDU Session Anchor UPF. [31]

**Message flow.**  
2. UPF -> SMF: Downlink Data Report (via N4) indicating the PDR for the first arriving or discarded downlink packet [32]  

**Mechanisms.** Buffering of downlink data at the UPF allows the UPF to store packets when the PDU Session is deactivated, and the UPF reports the arrival or discard of packets to the SMF via a Downlink Data Report message over N4. This mechanism ensures that downlink data is not lost and is delivered when the PDU Session is reactivated. The data forwarding tunnel over N9 enables the transfer of buffered packets from an old UPF to a newly allocated UPF when the PDU Session is reactivated. [32][31]  

**Key parameters and conditions.**  
- Buffering instruction: conditional; depends on SMF configuration and policy (e.g., reporting arrival of first packet or first discarded packet) [32]  
- Downlink Data Report: mandatory when first packet arrives or when a packet is discarded; sent via N4 with PDR identifier [32]  
- Data forwarding via N9: conditional; activated when a new UPF is allocated and the PDU Session is reactivated [31]  

**Specifications.** Stage 2 TS 23.501 v18.12.0 (Rel-18) §5.8.2.19.2 [32]; Stage 2 TS 23.501 v18.12.0 (Rel-18) §5.8.2.10 [31]; Stage 3 TS 29.244 v18.10.0 (Rel-18) §6.3.5.2 [33]  

**Release and implementation notes.** The buffering and tunneling behaviour is defined in Rel-18 and may be configured based on timers or amount of data; the SMF decides whether buffering timers or data amounts are handled by the UPF or SMF. The data forwarding via N9 is triggered only when a new UPF is allocated and the PDU Session is reactivated. [32][31]

_Check: 2 line(s) removed; unverified terms: Buffering instruction for downlink packets, Data forwarding via N9 tunnel when a new UPF is allocated to terminate the N3 connection, transferring buffered downlink packets from the old UPF to the new UPF (not found in the sources)._

_Search terms (curated): downlink data notification; buffering of downlink data at UPF; PFCP Session Report Request; N3 tunnel activation._

##### 2.2.2.2 QoS

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.203 v18.0.0; TS 23.501 v18.12.0 §5.7; TS 23.502 v18.14.0 §4.14.1; TS 23.502 v18.14.0 §4.3.3; TS 23.503 v18.12.0; TS 24.301 v18.9.0; TS 24.501 v18.14.0 §6.2.5; TS 29.212 v18.2.0; TS 29.213 v18.0.0; TS 29.244 v18.10.0; TS 29.274 v18.8.0; TS 29.512 v18.13.0; TS 29.513 v18.9.0; TS 37.324 v18.0.0; TS 38.300 v18.11.0; TS 38.415 v18.2.0; TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0. Search terms (suggested by the model): QoS Flow Establishment; QoS Flow Release; QoS Flow Management; QoS Parameter Configuration; QoS Flow Level Indication. Note: the retrieved text does not describe this layer for the procedure.

##### 2.2.2.3 Policy enforcement

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.203 v18.0.0; TS 23.214 v18.0.0; TS 23.501 v18.12.0 §5.14; TS 23.501 v18.12.0 §5.8.2; TS 23.502 v18.14.0 §4.16.5; TS 23.502 v18.14.0 §4.4.2; TS 23.503 v18.12.0; TS 23.548 v18.10.0; TS 29.212 v18.2.0; TS 29.244 v18.10.0; TS 29.512 v18.13.0; TS 29.513 v18.9.0; TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0. Search terms (suggested by the model): Policy Control Information; Policy and Charging Rules Function (PCRF) Interaction; Policy Enforcement Point (PEP) Interface; Service Request Message; Policy Decision Message. Note: the retrieved text does not describe this layer for the procedure.

### 2.3 5G core network service interfaces

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 29.500 v18.10.0; TS 29.501 v18.7.0; TS 29.504 v18.13.0; TS 29.510 v18.11.0; TS 29.520 v18.15.0; TS 29.522 v18.13.0. Search terms (suggested by the model): 3GPP TS 23.501; 3GPP TS 29.513; 3GPP TS 29.514; 3GPP TS 29.515; 3GPP TS 29.516. Note: the retrieved text does not describe this layer for the procedure.

## 3 Service layer procedure

### 3.1 Ims service layer procedures

**Not applicable, according to the indexed specifications.** The sources describe the handling of UE-originating requests and the S-CSCF's role in filtering and routing based on initial filter criteria, but do not mention any mechanism or layer related to a "Network Triggered Service Request Procedure" involving the IMS service layer procedures.

Searched: TS 23.167 v18.2.0; TS 23.216 v18.0.0; TS 23.218 v18.0.0; TS 23.221 v18.0.0; TS 23.228 v18.12.0; TS 23.292 v18.0.0; TS 23.501 v18.12.0 §5.16.3; TS 23.501 v18.12.0 §5.16.4; TS 23.502 v18.14.0 §4.13.4; TS 23.502 v18.14.0 §4.13.6; TS 24.229 v18.11.0; TS 24.292 v18.0.0; TS 26.114 v18.13.0; TS 29.214 v18.4.0; TS 29.514 v18.13.0. Search terms (suggested by the model): IMS Service Request; UE-Initiated Service Request; Network-Initiated Service Request; Service Request Message; SIP Invite.

### 3.2 Location procedures

**Applicable to this procedure.** The "Location procedures" layer is used in the Network Triggered Service Request Procedure to establish a signalling connection with the UE when the UE is in CM IDLE state, as defined in clause 4.2.3.3 of TS 23.502 , and to request the current location of the UE via the Nlmf_Location_DetermineLocation service operation, as described in [1] and [2].

**Purpose.** This layer enables the network to request and obtain the current location of a UE when a location service is triggered by the network, particularly in scenarios such as emergency services or regulatory location requests. It initiates the necessary signaling to establish a connection with the UE and coordinates with the LMF to determine the UE’s location using positioning procedures. [1]

**Network functions and interfaces.** The GMLC interacts with the UDM via the Nudm_SubscriberDataManagement service to retrieve subscriber data. The GMLC then invokes the Namf_Location_ProvidePositioningInfo service operation with the AMF to request UE location. The AMF selects an LMF and invokes the Nlmf_Location_DetermineLocation service operation to determine the UE’s location. [1]

**Message flow.**  
1. External LCS client -> GMLC: Location Request (with SUPI/GPSI, QoS, UE unaware indication, Supported GAD shapes) [1]  
2. GMLC -> UDM: Nudm_UECM_Get (with SUPI/GPSI) [1]  
3. GMLC -> AMF: Namf_Location_ProvidePositioningInfo (with SUPI, client type, QoS, UE unaware indication, Supported GAD shapes) [1]  
4. AMF -> LMF: Nlmf_Location_DetermineLocation (with LCS Correlation identifier, serving cell identity, client type, UE Positioning Capability if available, UE unaware indication, QoS, Supported GAD shapes) [1]  

**Mechanisms.** The layer relies on the Nlmf_Location_DetermineLocation service operation to initiate positioning procedures with the LMF, which may use UE assisted or UE based positioning as defined in clause 6.11.1. This mechanism enables the LMF to request location information from the UE via Downlink Positioning messages and receive Uplink Positioning messages in response, facilitating accurate location determination. [1][2]  

**Key parameters and conditions.**  
- LCS Correlation identifier: mandatory; used to correlate location requests and responses across network functions. [1]  
- Serving cell identity: mandatory; includes identity of the Primary Cell in the Master RAN node and Secondary RAN node when available. [1]  
- UE unaware indication: conditional; if present, skips steps involving network triggered Service Request when UE is in CM_IDLE or RRC_INACTIVE state. [1]  
- Client type: mandatory; identifies the type of client (e.g., emergency service) initiating the location request. [1]  
- UE Positioning Capability: optional; if available, included in the request to support UE-based positioning. [1]  

**Specifications.** Stage 2 TS 23.273 v18.12.0 (Rel-18) §6.1.1, §6.10.1, §6.11.1; Stage 2 TS 23.273 v18.12.0 (Rel-18) §6.3.1; Stage 3 TS 29.518 (Namf_Communication), TS 29.503 (Nudm_SubscriberDataManagement), TS 29.518 (Namf_Communication_N1N2MessageTransfer), TS 29.518 (Namf_Communication_N1MessageNotify). [1][34][2][35]  

**Release and implementation notes.** The procedure is defined for all indexed releases of Rel-18. The use of UE unaware indication and the handling of RRC state are conditional and depend on AMF configuration or RAN reporting. The inclusion of UE Positioning Capability and Supported GAD shapes is optional and may be implemented based on UE capabilities. [1][34][2]

_Search terms (suggested by the model): Location Update Request; Location Area Update; Tracking Area Update; Service Request; UE-Initiated Service Request._

## 4 Operations and management layer procedures

**Not applicable, according to the indexed specifications.** The sources do not describe any role for the operations and management layer procedures in the Network Triggered Service Request Procedure, as the referenced documents relate to QoS parameters, interface definitions, and SMS over NAS measurements, none of which pertain to the triggering or execution of service requests.

Searched: TS 23.501 v18.12.0 §5.25; TS 28.313 v18.2.0; TS 28.541 v18.15.0; TS 28.550 v18.6.0; TS 28.552 v18.12.0; TS 28.554 v18.9.0; TS 32.401 v18.0.0; TS 32.404 v18.3.0; TS 32.432 v18.0.0; TS 32.436 v18.0.0; TS 32.522 v11.7.0; TS 36.314 v18.0.0; TS 38.314 v18.0.0. Search terms (suggested by the model): 3GPP TS 23.501; 3GPP TS 24.501; 3GPP TS 29.501; 3GPP TS 24.301; 3GPP TS 23.502.

## 5 Charging procedures

**Not applicable, according to the indexed specifications.** The sources describe charging procedures related to quota creation, notification, and release of charging sessions, but none of them link these to the "Network Triggered Service Request Procedure" or indicate that charging procedures are triggered, used, or relied upon in this specific procedure.

Searched: TS 23.203 v18.0.0; TS 23.501 v18.12.0 §5.12; TS 23.502 v18.14.0 §4.16.8; TS 23.502 v18.14.0 §4.4.4; TS 23.503 v18.12.0; TS 29.244 v18.10.0; TS 32.240 v18.9.0; TS 32.291 v18.13.0; TS 32.298 v18.10.0; TS 32.299 v18.0.0. Search terms (suggested by the model): 3GPP TS 23.501; 3GPP TS 23.502; 3GPP TS 23.503; 3GPP TS 23.504; 3GPP TS 23.505.

## 6 Legal intercept procedures

**Not applicable, according to the indexed specifications.** no text in the mapped specifications relates this layer to the procedure (nearest distance 1.02)

Searched: TS 23.501 v18.12.0 §5.2.7.

## Sources

[1] TS 23.273 v18.12.0 (Rel-18) §6.1.1 5GC-MT-LR procedure for the regulatory location service, step 1,2,3,4,5,6,7  
[2] TS 23.273 v18.12.0 (Rel-18) §6.11.1 UE Assisted and UE Based Positioning Procedure, step 1,2,3,4,5,6,7  
[3] TS 36.300 v18.8.0 (Rel-18) §10.1.5.0 General  
[4] TS 38.300 v18.11.0 (Rel-18) §9.2.6 Random Access Procedure  
[5] TS 38.321 v18.10.0 (Rel-18) §5.1.1 Random Access procedure initialization  
[6] TS 36.321 v18.5.0 (Rel-18) §5.1.1 Random Access Procedure initialization  
[7] TS 38.300 v18.11.0 (Rel-18) §9.2.2.1 Overview  
[8] TS 38.300 v18.11.0 (Rel-18) §9.2.5 Paging  
[9] TS 38.331 v18.11.0 (Rel-18) – RRCSetupRequest  
[10] TS 38.331 v18.11.0 (Rel-18) – RRCSetup  
[11] TS 38.331 v18.11.0 (Rel-18) – RRCSetupComplete  
[12] TS 38.300 v18.11.0 (Rel-18) §9.2.2.4.2 Network triggered transition from RRC_INACTIVE to RRC_CONNECTED, step 1,2,3,4  
[13] TS 36.300 v18.8.0 (Rel-18) §19.2.1.3 Initial Context Setup Function  
[14] TS 36.413 v18.4.0 (Rel-18) §8.3.1.1 General  
[15] TS 38.413 v18.11.0 (Rel-18) §8.3.1.1 General  
[16] TS 36.300 v18.8.0 (Rel-18) §19.2.2.3 Initial Context Setup procedure  
[17] TS 36.413 v18.4.0 (Rel-18) §8.6.2.1 Initial UE Message  
[18] TS 24.501 v18.14.0 (Rel-18) §5.6.2.2.1 General  
[19] TS 23.502 v18.14.0 (Rel-18) §4.2.3.3 Network Triggered Service Request  
[20] TS 24.301 v18.9.0 (Rel-18) §8.2.25 Service request  
[21] TS 24.501 v18.14.0 (Rel-18) §5.6.1.2.1 UE is not using 5GS services with control plane CIoT 5GS optimization  
[22] TS 29.502 v18.12.0 (Rel-18) §5.2.2.3.2.2 Activation of User Plane connectivity of a PDU session, step 1,2a  
[23] TS 29.502 v18.12.0 (Rel-18) §5.2.2.3.2.1 General  
[24] TS 29.502 v18.12.0 (Rel-18) §5.2.1 Service Description  
[25] TS 29.518 v18.15.0 (Rel-18) §A.2 Namf_Communication API  
[26] TS 23.501 v18.12.0 (Rel-18) §5.6.13 Always-on PDU session  
[27] TS 29.512 v18.13.0 (Rel-18) §4.2.4.1 General  
[28] TS 29.512 v18.13.0 (Rel-18) §4.2.1 Introduction  
[29] TS 29.512 v18.13.0 (Rel-18) §4.2.4.2 Requesting the update of the Session Management related policies  
[30] TS 29.512 v18.13.0 (Rel-18) §4.2.6.1 General  
[31] TS 23.501 v18.12.0 (Rel-18) §5.8.2.10 UP Tunnel Management  
[32] TS 23.501 v18.12.0 (Rel-18) §5.8.2.19.2 Buffering at UPF  
[33] TS 29.244 v18.10.0 (Rel-18) §6.3.5.2 UP Function Behaviour  
[34] TS 23.273 v18.12.0 (Rel-18) §6.10.1 5GC-NI-LR Procedure, step 1,2,3  
[35] TS 23.273 v18.12.0 (Rel-18) §6.3.1 Initiation and Reporting of Location Events, step 14,15  

_Citation check: 7 citation(s) to non-existent sources were removed._

## Run statistics

**Total run time:** 8 min 12 s (491.6 s)  
**Total tokens:** 965,926 (954,310 input, 11,616 output)

| Stage | Calls | Input tokens | Output tokens | Time (s) |
|---|---:|---:|---:|---:|
| Embedding | 118 | 2,246 | 0 | 1.3 |
| Reranking | 127 | 840,376 | 0 | 67.2 |
| LLM: section writer | 13 | 58,862 | 10,813 | 227.1 |
| LLM: search-term expansion | 15 | 2,362 | 508 | 27.4 |
| LLM: relevance judge | 10 | 36,847 | 20 | 28.7 |
| LLM: applicability | 4 | 13,617 | 275 | 15.2 |
| **Total** | **287** | **954,310** | **11,616** | **367.0** |

_Input tokens: prompts sent to the LLM, texts embedded, query-passage pairs reranked. Output tokens: text generated by the LLM. Stage time is time spent in that model; the rest of the run time is loading models, searching the index and the checks._
