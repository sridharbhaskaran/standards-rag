# Network Requested Service Request Procedure: structured explanation

**Release:** all indexed releases · **Model:** qwen3:4b-instruct-2507-q4_K_M · **Generated:** 2026-11-27 23:01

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
| 2.2.2.2 | non access stratum procedure > session management procedures > data path > QoS | Always | Explained |
| 2.2.2.3 | non access stratum procedure > session management procedures > data path > policy enforcement | Always | Not found in the retrieved text |
| 2.3 | non access stratum procedure > 5G core network service interfaces | Always | Not found in the retrieved text |
| 3.1 | service layer procedure > ims service layer procedures | **Applicable** | Explained |
| 3.2 | service layer procedure > Location procedures | **Applicable** | Explained |
| 4 | operations and management layer procedures | **Not applicable** | Not applicable |
| 5 | charging procedures | **Not applicable** | Not applicable |
| 6 | legal intercept procedures | **Not applicable** | Not applicable |

_Applicability: "Always" layers take part in every system procedure; the others are selectively applicable and are decided per procedure from the retrieved specifications._

_"Not applicable" means the indexed specifications do not show the layer taking part. A layer defined mainly in specifications that are not indexed (for example charging in TS 32.255, lawful interception in TS 33.127 and TS 33.128) can be reported as not applicable although it applies. Index those specifications and map them to the layer to decide it properly._

## Selectively applicable layers

- **3.1 Ims service layer procedures:** **Applicable to this procedure.** The IMS Service Layer procedures, specifically the S-CSCF handling of UE-originating requests, determine the served user identity, verify service subscription, apply initial filter criteria, and forward the request to the appropriate application server, as described in [1] and [2].
- **3.2 Location procedures:** **Applicable to this procedure.** The "Location procedures" layer is used in the "Network Requested Service Request Procedure" to initiate and manage the location determination process by invoking services such as Nlmf_Location_DetermineLocation towards the LMF, and Namf_Location_ProvidePositioningInfo towards the AMF, as described in [3] and [4].
- **4 Operations and management layer procedures:** **Not applicable, according to the indexed specifications.** no text in the mapped specifications relates this layer to the procedure (nearest distance 1.01)
- **5 Charging procedures:** **Not applicable, according to the indexed specifications.** The sources describe charging procedures related to quota creation, updates, notifications, and release, but none of these are linked to or part of the "Network Requested Service Request Procedure" which focuses on service request initiation and network setup, without any mention of charging being triggered or used in this specific procedure.
- **6 Legal intercept procedures:** **Not applicable, according to the indexed specifications.** no text in the mapped specifications relates this layer to the procedure (nearest distance 1.02)

## 1 Access stratum procedure (radio access procedure)

### 1.1 Physical layer access setup and MAC setup procedures

**Purpose.** This layer establishes initial radio access by configuring and initiating the random access procedure for the UE, enabling it to gain access to the network and synchronize with the base station. It performs the setup of physical layer resources and MAC parameters required for random access, including preamble transmission and power control. [5]

**Network functions and interfaces.** The MAC entity and the RRC layer are involved in initiating the random access procedure. The procedure is triggered by a PDCCH order or by RRC for specific events. [6]

**Message flow.**  
1. MAC entity -> UE: Random Access Procedure initialization (prach-ConfigurationIndex, prach-ConfigurationPeriodScaling-IAB, prach-ConfigurationFrameOffset-IAB, prach-ConfigurationSOffset-IAB, msgA-PRACH-ConfigurationIndex, preambleReceivedTargetPower, msgA-PreambleReceivedTargetPower, rsrp-ThresholdSSB, rsrp-ThresholdCSI-RS, msgA-RSRP-ThresholdSSB) [6]  
3. MAC entity -> UE: Random Access Response (RA response window size, mac-ContentionResolutionTimer, powerRampingStep, preambleTransMax-CE, preambleInitialReceivedTargetPower, DELTA_PREAMBLE) [7]  
4. UE -> MAC entity: Contention Resolution (Msg3) [8]  

**Mechanisms.** The random access procedure is initiated by a PDCCH order or by the MAC entity itself, and it relies on a single ongoing procedure at any time in the MAC entity. The procedure uses PRACH occasions for preamble transmission, with configuration parameters defined by RRC. The UE selects the RA type (4-step or 2-step) based on network configuration and RSRP thresholds. [6][6] The procedure supports both contention-based and contention-free access, with dedicated preambles assigned in CFRA cases. [8] The RA procedure is performed on the PCell or SCell, and for beam failure recovery, it uses SSB and CSI-RS thresholds. [6] The procedure includes power ramping and backoff parameters to ensure reliable transmission. [7]

**Key parameters and conditions.**  
- prach-ConfigurationIndex: mandatory; specifies the PRACH occasions for Msg1 transmission. [6]  
- prach-ConfigurationPeriodScaling-IAB: optional; applies to IAB-MTs, scales PRACH periodicity. [6]  
- prach-ConfigurationFrameOffset-IAB: optional; applies to IAB-MTs, offsets RO frame. [6]  
- prach-ConfigurationSOffset-IAB: optional; applies to IAB-MTs, offsets RO subframe or slot. [6]  
- msgA-PRACH-ConfigurationIndex: conditional; only used if 2-step RA type is selected. [6]  
- preambleReceivedTargetPower: mandatory; initial power for 4-step RA type. [6]  
- msgA-PreambleReceivedTargetPower: conditional; initial power for 2-step RA type. [6]  
- rsrp-ThresholdSSB: mandatory; used for SSB selection in 4-step RA; overridden for beam failure recovery. [6]  
- rsrp-ThresholdCSI-RS: mandatory; used for CSI-RS selection in 4-step RA; equal to rsrp-ThresholdSSB in beam failure recovery. [6]  
- msgA-RSRP-ThresholdSSB: conditional; used for SSB selection in 2-step RA type. [6]  
- RA_TYPE: conditional; set to 4-stepRA or 2-stepRA based on configuration and RSRP thresholds. [6]  
- powerRampingStep: mandatory; used for power ramping during preamble transmission. [7]  
- preambleTransMax-CE: mandatory; maximum number of preamble transmissions. [7]  
- preambleInitialReceivedTargetPower: mandatory; initial power for preamble transmission. [7]  
- DELTA_PREAMBLE: mandatory; preamble format offset. [7]  
- ra-CFRA-Config: conditional; used for NB-IoT UEs. [7]

**Specifications.** Stage 2: TS 38.300 [8] §9.2.6; TS 38.321 [6] §5.1.1; TS 36.321 [7] §5.1.1. Stage 3: TS 38.321 [6] §5.1.1; TS 38.321 [9] §5.1.6. [6][7][6][9]

**Release and implementation notes.** The procedure supports both 4-step and 2-step RA types, with selection based on RSRP thresholds and network configuration. For NB-IoT, the procedure is performed on the anchor carrier or a non-anchor carrier. The network does not configure CFRA resources for both 4-step and 2-step RA types simultaneously for a BWP. Implementation may decide whether to continue or start a new RA procedure if one is already ongoing. [5][8][7] For IAB-MTs, PRACH configuration parameters with IAB extensions are optional. [6] The RA procedure on an SCell or LTM candidate cell is only initiated by a PDCCH order with ra-PreambleIndex ≠ 0b000000. [6] The backoff parameter is set to 0 ms initially. [7] The RN suspends its subframe configuration

_Check: 2 line(s) removed; unverified terms: Random Access Preamble transmission, Completion of Random Access Procedure (not found in the sources)._

_Search terms (curated): paging occasion and paging frame; PDCCH with P-RNTI for paging; PCH reception; random access procedure; paging early indication._

### 1.2 RAN layer 2 procedures

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 36.300 v18.8.0; TS 38.300 v18.11.0; TS 36.314 v18.0.0; TS 36.322 v18.0.0; TS 36.323 v18.0.0; TS 37.324 v18.0.0; TS 38.314 v18.0.0; TS 38.322 v18.2.0; TS 38.323 v18.5.0. Search terms (suggested by the model): Service Request procedure; RRC Connection Setup; RRC Setup Request; RRC Reconfiguration; RRC Release. Note: the retrieved text does not describe this layer for the procedure.

### 1.3 RRC procedures

**Purpose.** The RRC procedures in the Network Requested Service Request Procedure enable the network to trigger a UE in RRC_INACTIVE to resume its connection by paging it using the I-RNTI and initiating an RRC connection setup when the UE responds. This allows the network to deliver downlink data or signalling to a UE that is in a power-saving state without requiring a full re-establishment of the connection. [10]

**Network functions and interfaces.** The AMF (acting as the producer) sends RAN Paging Request messages to the gNB via the N2 NGAP interface. The gNB performs the paging in the RNA (RAN-based Notification Area) and may send XnAP RAN Paging to neighbour gNBs if the RNA includes their cells. The UE receives the paging via the RRC layer and responds with an RRCSetupComplete message containing dedicated NAS messages. [10]

**Message flow.**  
1. AMF -> gNB: RAN Paging Request (with Paging Area Information, Paging Attempt Count, Intended Number of Paging Attempts, Next Paging Area Scope) [11]  
2. gNB -> UE: Paging message (with I-RNTI, Paging Area Information, Paging Attempt Count, Intended Number of Paging Attempts, Next Paging Area Scope) [10]  
3. UE -> gNB: RRCSetupRequest (to initiate RRC connection setup) [12]  
4. gNB -> UE: RRCSetup (to establish SRB1) [13]  
5. UE -> gNB: RRCSetupComplete (with dedicatedNAS-Message, selectedPLMN-Identity, registeredAMF, s-NSSAI-List, ng-5G-S-TMSI-Value) [14]

**Mechanisms.** The RRC procedures rely on paging via the I-RNTI to trigger a UE in RRC_INACTIVE to respond, which initiates an RRC connection setup. The RRCSetupRequest message is used by the UE to request RRC connection establishment, and the RRCSetup message is used by the gNB to establish SRB1, enabling the delivery of NAS messages. The RRCSetupComplete message includes dedicated NAS messages that allow the UE to resume service. Paging is optimized using subgrouping to reduce UE power consumption, and the paging area and attempt information are shared across gNBs to ensure consistent paging behavior. [10][11][12][13][14]

**Key parameters and conditions.**  
- I-RNTI: mandatory; used in the paging message to identify the UE. [10]  
- Paging Area Information: mandatory; specifies the RNA cells where paging occurs. [11]  
- Paging Attempt Count: mandatory; incremented at each paging attempt; reset if UE transitions to CM-CONNECTED. [11]  
- Intended Number of Paging Attempts: optional; indicates how many attempts are planned. [11]  
- Next Paging Area Scope: optional; indicates whether the paging area will be modified in the next attempt. [11]  
- RRCSetupRequest: mandatory; sent by UE to request RRC connection setup. [12]  
- RRCSetup: mandatory; sent by gNB to establish SRB1. [13]  
- RRCSetupComplete: mandatory; sent by UE to confirm RRC connection setup and include dedicated NAS messages. [14]  

**Specifications.** Stage 2 TS 38.300 v18.11.0 §9.2.2.4.2 (Network triggered transition from RRC_INACTIVE to RRC_CONNECTED), §9.2.5 (Paging), and Stage 3 TS 38.331 v18.11.0 (RRCSetupRequest, RRCSetup, RRCSetupComplete). [10][11][12][13][14]

**Release and implementation notes.** For UEs in RRC_INACTIVE with eDRX cycle longer than 10.24 seconds, the gNB may perform RAN paging based on implementation. The use of subgrouping for paging monitoring is optional and depends on network and UE support, with subgrouping support broadcasted in system information. The RRC state (RRC_IDLE or RRC_INACTIVE) does not affect subgroup assignment. [10][11]

_Search terms (curated): Paging message and PagingRecord; RRCSetupRequest; RRCSetup; RRCSetupComplete dedicatedNAS-Message; RAN paging for RRC_INACTIVE; discontinuous reception for paging._

### 1.4 RAN to core interface procedure

**Purpose.** The RAN to core interface procedure in the Network Requested Service Request Procedure establishes the initial UE context at the NG-RAN node and enables the transfer of NAS messages from the UE to the core network, facilitating the transition from idle to active state. It supports the setup of UE context including security, radio capability, and mobility information, and may piggyback NAS messages in the initial setup message. [15][16][17]

**Network functions and interfaces.** The eNB (NG-RAN node) and the AMF (Access and Mobility Management Function) are the primary entities involved. The procedure operates over the NGAP (Next Generation Access Point) interface, specifically through the N1 interface (NG-RAN to AMF), which carries NAS messages and UE context information. [17]

**Message flow.**  
1. AMF -> eNB: INITIAL UE MESSAGE (<NAS-PDU>, <eNB UE S1AP ID>, <TAI IE>, <S-TMSI IE>, <GUMMEI IE>, <CSG Id IE>, <Cell Access Mode IE>, <GW Transport Layer Address IE>, <Relay Node Indicator IE>, <L-GW Transport Layer Address IE>, <LHN ID IE>, <Tunnel Information for BBF IE>, <MME Group ID IE>, <UE Usage Type IE>, <DCN ID IE>) [18]  
2. eNB -> AMF: INITIAL CONTEXT SETUP RESPONSE (<successful operation>) [19]

**Mechanisms.** The Initial Context Setup procedure establishes the necessary overall initial UE context at the NG-RAN node, including E-RAB context, security key, mobility restriction list, UE radio capability, and UE security capabilities. This mechanism enables fast idle-to-active transitions by setting up the required signaling and security context. [16][17] The Initial UE Message procedure allows the eNB to forward the first UL NAS message to the AMF as a NAS-PDU, which is critical for initiating NAS procedures and establishing the UE context. [18] The procedure relies on UE-associated signaling to ensure that context and NAS messages are properly synchronized and delivered in sequence. [17]

**Key parameters and conditions.**  
- NAS-PDU: mandatory; included in the INITIAL UE MESSAGE message as the first UL NAS message received via RRC. [18]  
- eNB UE S1AP ID: mandatory; allocated by the eNB and included in the INITIAL UE MESSAGE message to uniquely identify the UE at the eNB. [18]  
- TAI IE: conditional; included if the UE is being registered in a tracking area; indicates the tracking areas for paging. [18]  
- S-TMSI IE: conditional; included if the eNB receives it from the radio interface. [18]  
- GUMMEI IE: conditional; included if the eNB receives it and does not support NNSF. [18]  
- CSG Id IE: conditional; included if RRC connection establishment originates from a CSG cell. [18]  
- Cell Access Mode IE: conditional; included if RRC connection establishment originates from a hybrid cell. [18]  
- GW Transport Layer Address IE: conditional; included if the eNB has a L-GW function for LIPA operation or if received in INITIAL UE MESSAGE. [18]  
- LHN ID IE: conditional; included if present in INITIAL UE MESSAGE and used by MME for LIPA. [18]  
- Tunnel Information for BBF IE: conditional; included if received and used by MME for BBF operations. [18]  
- MME Group ID IE: conditional; indicates rerouted message and used by MME for routing. [18]  
- UE Usage Type IE: conditional; used by DCN to select MME if supported. [18]  
- DCN ID IE: conditional; used by MME to select DCN if supported. [18]

**Specifications.**  
- Stage 2: TS 36.300 v18.8.0 (Rel-18) §19.2.1.3 [15], §19.2.2.3 [19], §8.3.1.1 [16]  
- Stage 3: TS 38.413 v18.11.0 (Rel-18) §8.3.1.1 [17], §8.5.1.2 [20], §8.6.2.1 [18]

**Release and implementation notes.** The procedure may be initiated by the AMF either when a UE-associated logical NG-connection exists or upon receiving the RAN UE NGAP ID IE in an INITIAL UE MESSAGE message. The AMF may be configured to trigger the procedure for all NAS procedures or on a per-NAS procedure basis depending on operator configuration. In cases of NB-IoT and MTC, the first UL NAS message may be received in the RRCEarlyDataRequest message instead of the RRC CONNECTION SETUP COMPLETE message. [18] The handling of optional parameters (e.g., GUMMEI, CSG Id) is conditional and depends on eNB support and received radio interface data. [18] The use of paging assistance data (e.g., recommended cells) is optional and may be applied only if included in the PAGING message. [20] The procedure does not mandate failure handling behavior, allowing either implicit or explicit release of UE context. [19]

_Search terms (curated): NGAP Paging procedure; Initial UE Message carrying NAS-PDU; Initial Context Setup; recommended cells for paging._

### 1.5 CU-DU Split NGRAN Procedures

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 36.300 v18.8.0; TS 38.300 v18.11.0; TS 37.482 v18.1.0; TS 37.483 v18.6.0; TS 38.401 v18.7.0; TS 38.472 v18.1.0; TS 38.473 v18.11.0; TS 38.474 v18.0.0. Search terms (suggested by the model): CU-DU Split NGRAN Procedures: Network Requested Service Request Procedure; Service Request Procedure; Service Request Message; Initial UE Radio Connection Setup; RRC Setup Request. Note: the retrieved text does not describe this layer for the procedure.

## 2 Non access stratum procedure

### 2.1 Mobility management procedure

#### 2.1.1 Access and authentication

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.501 v18.12.0 §5.10; TS 23.501 v18.12.0 §5.2; TS 23.502 v18.14.0 §4.2.9; TS 23.502 v18.14.0 §4.6; TS 23.502 v18.14.0 §4.7; TS 24.301 v18.9.0; TS 24.302 v18.7.0; TS 24.501 v18.14.0 §4.4; TS 24.501 v18.14.0 §5.4.1; TS 24.501 v18.14.0 §5.4.2; TS 24.501 v18.14.0 §5.4.3; TS 24.502 v18.8.0; TS 29.273 v18.6.0; TS 29.503 v18.13.0; TS 29.509 v18.6.0; TS 29.511 v18.3.0; TS 33.401 v18.3.0; TS 33.402 v18.1.0; TS 33.501 v18.12.0; TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0. Search terms (suggested by the model): 3GPP TS 38.331; 3GPP TS 38.350; 3GPP TS 38.354; 3GPP TS 38.368. Note: the retrieved text does not describe this layer for the procedure.

#### 2.1.2 Registration

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0; TS 23.272 v18.0.0; TS 23.316 v18.7.0; TS 23.402 v18.3.0; TS 23.501 v18.12.0 §5.3.2; TS 23.501 v18.12.0 §5.3.3; TS 23.502 v18.14.0 §4.12.2; TS 23.502 v18.14.0 §4.2.2; TS 24.301 v18.9.0; TS 24.302 v18.7.0; TS 24.501 v18.14.0 §5.5; TS 24.502 v18.8.0; TS 29.273 v18.6.0; TS 29.503 v18.13.0; TS 29.507 v18.8.0; TS 29.518 v18.15.0; TS 36.413 v18.4.0; TS 38.413 v18.11.0. Search terms (suggested by the model): 3GPP TS 24.501; 3GPP TS 24.301; 3GPP TS 24.502; 3GPP TS 24.384; 3GPP TS 24.503. Note: the retrieved text does not describe this layer for the procedure.

#### 2.1.3 Mobility

**Purpose.** This layer manages the UE's transition from 5GMM-IDLE to 5GMM-CONNECTED mode by initiating the service request procedure when the UE receives a paging request or a notification from the network, or when uplink data or signalling is pending. It ensures that the UE establishes a NAS signalling connection and radio and S1 bearers as required. [21]

**Network functions and interfaces.** The AMF (Access and Mobility Management Function) interacts with the UE via the N1 NAS interface to initiate or receive the service request procedure. [22]

**Message flow.**  
1. UE -> AMF: SERVICE REQUEST (Service type, UE request type, 5G-S-TMSI, Uplink data status IE, PDU session status IE, Paging restriction IE) [23]  

**Mechanisms.** The service request message is sent by the UE to request the establishment of a NAS signalling connection and radio and S1 bearers. The AMF initiates paging when downlink signalling or user data is pending and no paging restriction is applied. If the UE is in 5GMM-IDLE mode and receives a paging request, it triggers the service request procedure. The AMF may also trigger the procedure when the UE receives a notification of non-3GPP access or when uplink data or signalling is pending. [21]

**Key parameters and conditions.**  
- Service type: mandatory; indicates whether the request is for signalling or mobile terminated services. [23]  
- UE request type: mandatory; set to "NAS signalling connection release" or "Rejection of paging" depending on context. [23]  
- 5G-S-TMSI: mandatory; included in the SERVICE REQUEST message. [23]  
- Uplink data status IE: conditional; included only if the UE has pending user data for active PDU sessions or is outside the LADN service area. [23]  
- Paging restriction IE: optional; may include the UE's preference for paging restrictions. [23]  
- PDU session status IE: optional; indicates active PDU sessions not in inactive state. [23]  

**Specifications.** Stage 3 TS 24.301 v18.9.0 (Rel-18) §8.2.25 Service request; Stage 3 TS 24.501 v18.14.0 (Rel-18) §5.6.1.8, §5.6.1.2.1, §5.6.2.2.1 General. [24][23][22]

**Release and implementation notes.** The procedure can be triggered by the network via paging or notification, and the AMF may choose between paging and notification based on implementation. In NB-N1 mode, the service request is restricted when the number of active PDU sessions exceeds the UE's supported maximum or when user-plane resources are already at capacity. The handling of multiple service request messages or conflicting information elements is implementation-dependent. [21]

_Check: 1 line(s) removed; unverified terms: NOT_COVERED, SERVICE ACCEPT (not found in the sources)._

_Search terms (curated): SERVICE REQUEST message; 5GMM paging procedure; CM-IDLE to CM-CONNECTED; Service Accept._

#### 2.1.4 Event exposure

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0; TS 29.517 v18.11.0. Search terms (suggested by the model): Event Exposure Procedure; Service Request Procedure; Mobility Management Procedure; Network Requested Service Request Message; UE Capability Information. Note: the retrieved text does not describe this layer for the procedure.

### 2.2 Session management procedures

#### 2.2.1 Control path

##### 2.2.1.1 Session setup

**Purpose.** This layer enables the activation of the user plane connection for a PDU session by the NF Service Consumer (e.g. AMF) requesting the SMF to establish a N3 tunnel between the 5G-AN and UPF, including the transport layer address and tunnel endpoint for uplink traffic. It ensures the user plane connectivity is set to ACTIVATING during establishment and updates the UPF accordingly if the session was previously activated. [25]

**Network functions and interfaces.** The AMF (NF Service Consumer) interacts with the SMF via the [unverified: Nsmf_PDUSession service operation] over the N11 interface. [IM]

**Message flow.**  

**Mechanisms.** The procedure relies on the [unverified: Nsmf_PDUSession service operation] to transfer the request and response between the AMF and SMF, and on the Update SM Context service operation to propagate the updated session state to the AMF. The N2 SM information is used to instruct the 5G-AN to assign resources for the PDU session, including the uplink termination point via the UPF’s GTP-U F-TEID. [26]

**Key parameters and conditions.**  
- upCnxState: mandatory; set to ACTIVATING during activation request [25]  
- user location and access type: optional; included if modified [25]  
- indication of UE inside/outside LADN: conditional; only if the DNN corresponds to a LADN [25]  
- access type for re-activation: mandatory for MA-PDU sessions; specifies the access type over which registration or service request was received [25]  
- MO Exception Data Counter: conditional; included only if UE accessed network via "MO exception data" RRC cause [25]  
- n3gPathSwitchExecutionInd IE: conditional; included only if AMF receives the indication and SMF supports non-3GPP path switching [25]  

**Specifications.** Stage 2 TS 23.501 v18.12.0 (Rel-18) §5.6.13; Stage 3 TS 29.502 v18.12.0 (Rel-18) §5.2.2.3.2.2 and §5.2.2.3.2.1 [25][26]  

**Release and implementation notes.** The procedure applies to all indexed releases. For always-on PDU sessions, the SMF determines eligibility based on local policies and S-NSSAI area restrictions, and may reactivate the session upon UE entry into the NS-AoS of the S-NSSAI. [27]

_Check: 2 line(s) removed; unverified terms: Nsmf_PDUSession service operation (not found in the sources)._

_Search terms (curated): Namf_Communication_N1N2MessageTransfer; user plane activation of PDU sessions; Nsmf_PDUSession_UpdateSMContext._

##### 2.2.1.2 Session policy

**Purpose.** The session policy layer enables the PCF to provide policy and charging control decisions to the SMF in response to policy control triggers related to session management, including the creation, update, and deletion of SM Policy Associations. It supports dynamic policy provisioning and enforcement for PDU sessions, including QoS, traffic control, and usage monitoring. [28]

**Network functions and interfaces.** The PCF (Policy and Charging Function) and the SMF (Session Management Function) interact via the N7 reference point using the Npcf_SMPolicyControl service. [28][IM]

**Message flow.**  
1. SMF -> PCF: Npcf_SMPolicyControl_Create (request for creation of SM Policy Association) [29]  
2. PCF -> SMF: Npcf_SMPolicyControl_UpdateNotify (provision of updated policies or deletion of SM Policy Association) [30]  
3. SMF -> PCF: Npcf_SMPolicyControl_Update (request for update of session management policies when trigger condition is met) [31]  
4. PCF -> SMF: Npcf_SMPolicyControl_UpdateNotify (response with updated policies or deletion of policy association) [30]  

**Mechanisms.** The session policy layer relies on the Npcf_SMPolicyControl_Create service operation to initiate a SM Policy Association between the SMF and PCF. It uses the Npcf_SMPolicyControl_UpdateNotify service operation to deliver updated policies or trigger deletion of the policy association. Policy decisions are encoded in the SmPolicyDecision data structure, which includes session rules, PCC rules, QoS decisions, and traffic control decisions. These mechanisms enable dynamic policy enforcement and adaptation to session management triggers. [28][32][30]

**Key parameters and conditions.**  
- SmPolicyDecision: mandatory; contains policy decisions such as session rules, PCC rules, QoS decisions, and traffic control decisions; encoded in the "sessRules", "pccRules", "qosDecs", "traffContDecs", "umDecs", "qosMonDecs", "conds", "qosChars", and other attributes as defined in clause 4.2.6. [32]  
- Trigger condition: conditional; only applied when a policy control request trigger related to session management is met; the trigger may include RAT change or other session-related events. [28]  
- UpdateNotify: mandatory when PCF initiates policy update or deletion; may include new policy data or indication of deletion. [30]  
- EMDBV feature: conditional; if supported, PCF uses extMaxDataBurstVol attribute for values >4095 Bytes; otherwise, uses maxDataBurstVol. [29]  
- VPLMN Specific Offloading Policy: conditional; may be updated or removed if HR-SBO feature is supported and new VPLMN offload information is received. [33]  

**Specifications.** Stage 2 TS 23.503 v18.12.0 (Rel-18) §5.3.2; Stage 3 TS 29.512 v18.13.0 (Rel-18) §4.2.2.1, §4.2.3.1, §4.2.4.1, §4.2.6.1. [28][29][30][32][33]

**Release and implementation notes.** In this release, network slice usage control information provisioning/update/removal is not supported in roaming scenarios. The PCF may reject requests due to incoherent session information, conflicting packet filters, or missing parameters, and must return appropriate HTTP error responses with cause codes. The feature "ES3XX" may trigger an HTTP redirect if supported. [33][31]

_Search terms (suggested by the model): Session-Initiation-Request; Session-Modification-Request; Session-Release-Request; Session-Description-Message; Policy-and-Enforcement-Point-Interaction._

##### 2.2.1.3 Event exposure

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 29.508 v18.11.0; TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0. Search terms (suggested by the model): Event Exposure Request; Event Exposure Response; Service Request; Service Accept; Session Management Information Exchange. Note: the retrieved text does not describe this layer for the procedure.

#### 2.2.2 Data path

##### 2.2.2.1 GTPU tunnel setup

**Purpose.** The GTPU tunnel setup layer establishes and manages data forwarding tunnels between the (R)AN and UPF over the N3 interface, enabling downlink data transport for a PDU Session. It ensures that when a PDU Session is activated, a tunnel is established to forward data, and when the UP connection is deactivated, buffering and tunnel reconfiguration are managed to maintain data continuity. [34]

**Network functions and interfaces.** The UPF and the (R)AN are involved via the N3 interface. The UPF may also establish tunnels between UPFs over the N9 interface when multiple UPFs are involved in a PDU Session. [34]

**Message flow.**  
2. (R)AN -> UPF: Downlink Data Notification (upon receipt of downlink data for a UE in connected mode without a corresponding downlink bearer) [35]  

**Mechanisms.** The layer relies on [unverified: N3 tunnel activation] to establish a data path between the (R)AN and UPF. This tunnel enables downlink data transport when the UP connection is active. When the UP connection is deactivated, the UPF buffers downlink data and maintains the tunnel to forward buffered packets to the PDU Session Anchor UPF when a new UPF is allocated or when the UP connection is deactivated. [34]  

**Key parameters and conditions.**  
- Downlink Data Notification: mandatory when downlink data arrives for a UE in connected mode without a corresponding downlink bearer; optional if the SGW receives an Error Indication or during network triggered service restoration. [35]  

**Specifications.** Stage 2 TS 23.501 v18.12.0 (Rel-18) §5.8.2.10 UP Tunnel Management; Stage 3 TS 29.244 v18.10.0 (Rel-18) §5.18.1 General. [34]  

**Release and implementation notes.** The enhanced PFCP association release feature (EPFAR) is supported only when both CP and UP functions support it, and it is not used when the MPAS feature is active unless it is the last PFCP association between the UPF and any SMF in the SMF set. [36]  

[unverified: NOT_COVERED]: The sources do not describe the buffering of downlink data at UPF, the PFCP Session Report Request, or the [unverified: N3 tunnel activation] mechanism in the context of the GTPU tunnel setup layer within the Network Requested Service Request Procedure.

_Check: 3 line(s) removed; unverified terms: NOT_COVERED, N3 tunnel activation, Data forwarding tunnel establishment (not found in the sources)._

_Search terms (curated): downlink data notification; buffering of downlink data at UPF; PFCP Session Report Request; N3 tunnel activation._

##### 2.2.2.2 QoS

**Purpose.** The QoS layer in the Network Requested Service Request Procedure ensures that user plane traffic is differentiated and treated according to specified quality of service requirements within a PDU Session. It establishes, manages, and releases QoS Flows based on authorized QoS profiles and policies, enabling fine-grained control over traffic treatment at the flow level. [37][38][39]

**Network functions and interfaces.** The SMF determines the authorized QoS of a QoS Flow using PCC rules and notifies the PCF if the QoS Flow is removed or if Guaranteed Bit Rate (GFBR) can no longer be guaranteed. The SMF provides QoS profiles and rules to the NG-RAN via the N2 interface, and the PCF may provide PDU Set QoS Parameters to the SMF as part of the QoS profile. The QoS Flow is controlled by the SMF and managed through the PDU Session Establishment and Modification procedures. [37][38][39]

**Message flow.**  
1. SMF -> NG-RAN: QoS Flow Establishment Request (QFI, 5QI, ARP, GFBR, MFBR, Maximum Packet Loss Rate, Delay Critical Resource Type, Notification Control) [38][39]  
2. NG-RAN -> UE: RRCReconfiguration (QFI to DRB mapping rule) [40]  
3. UE -> NG-RAN: RRCReconfigurationComplete [40]  
4. NG-RAN -> SMF: PDU SESSION RESOURCE MODIFY RESPONSE (QFI, QoS Flow Release) [40]

**Mechanisms.** The QoS layer relies on QoS Flow Establishment to set up flows with specific QoS parameters such as 5QI, ARP, GFBR, MFBR, and Maximum Packet Loss Rate, which are derived from authorized QoS and policy rules. The PCC framework enables dynamic control of QoS reservation procedures, allowing for downgrading or upgrading of requested QoS during UE-initiated flow establishment or modification. QoS Flow Management is implemented through the SMF, which maintains QoS profiles and rules and associates them with PDU Sessions, enabling enforcement of QoS at the QoS Flow level. QoS Flow Release is triggered when the SMF detects removal of a QoS Flow or when GFBR can no longer be guaranteed, and the NG-RAN performs the actual release via RRC signaling to the UE. [37][38][39][40]

**Key parameters and conditions.**  
- QFI: mandatory; unique within a PDU Session; may be dynamically assigned or equal to 5QI [38]  
- 5QI: mandatory; used to identify QoS Flow and determine QoS parameters [38][39]  
- ARP: mandatory; specifies priority and preemption behavior [39]  
- GFBR: conditional; only applies to GBR QoS Flows; provided for GBR flows in both UL and DL [39]  
- MFBR: conditional; only applies to GBR QoS Flows; provided for GBR flows in both UL and DL [39]  
- Maximum Packet Loss Rate: conditional; only provided for GBR QoS flows belonging to voice media [39]  
- Delay Critical Resource Type: mandatory for GBR QoS flows [39]  
- Reflective QoS Attribute (RQA): optional; indicates traffic subject to reflective QoS at NAS level [39]

**Specifications.** Stage 2 TS 23.503 v18.12.0 (Rel-18) §4.3.3.2.2; Stage 2 TS 23.501 v18.12.0 (Rel-18) §5.7.1.1; Stage 3 TS 29.244 v18.10.0 (Rel-18) §5.4.4; Stage 3 TS 38.300 v18.11.0 (Rel-18) §12.1; Stage 3 TS 29.513 v18.9.0 (Rel-18) §B.4.2 [37][38][41][39][42]

**Release and implementation notes.** The QoS Flow level control and enforcement mechanisms are defined in Rel-18 and are consistent across all indexed releases. The handling of GBR and non-GBR QoS Flows is specified, and the use of QFI as the finest granularity of QoS differentiation is mandatory. The PCC framework's ability to support QoS control in the presence of NAT devices is specified, but implementation details are left to the vendor. [37][38][39]

_Search terms (suggested by the model): QoS Flow Establishment; QoS Flow Release; QoS Flow Management; QoS Parameter Configuration; QoS Flow Level Control._

##### 2.2.2.3 Policy enforcement

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.203 v18.0.0; TS 23.214 v18.0.0; TS 23.501 v18.12.0 §5.14; TS 23.501 v18.12.0 §5.8.2; TS 23.502 v18.14.0 §4.16.5; TS 23.502 v18.14.0 §4.4.2; TS 23.503 v18.12.0; TS 23.548 v18.10.0; TS 29.212 v18.2.0; TS 29.244 v18.10.0; TS 29.512 v18.13.0; TS 29.513 v18.9.0; TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0. Search terms (suggested by the model): Policy Control Information; Policy and Charging Rules Enforcement; Policy Control Message; Service Request; Policy Enforcement Decision. Note: the retrieved text does not describe this layer for the procedure.

### 2.3 5G core network service interfaces

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 29.500 v18.10.0; TS 29.501 v18.7.0; TS 29.504 v18.13.0; TS 29.510 v18.11.0; TS 29.520 v18.15.0; TS 29.522 v18.13.0. Search terms (suggested by the model): 3GPP TS 23.501; 3GPP TS 29.511; 3GPP TS 29.513; 3GPP TS 29.514; 3GPP TS 29.515. Note: the retrieved text does not describe this layer for the procedure.

## 3 Service layer procedure

### 3.1 Ims service layer procedures

**Applicable to this procedure.** The IMS Service Layer procedures, specifically the S-CSCF handling of UE-originating requests, determine the served user identity, verify service subscription, apply initial filter criteria, and forward the request to the appropriate application server, as described in [1] and [2].

**Purpose.** This layer determines the served user identity and checks whether the request matches subscribed services and initial filter criteria, then forwards the request to the appropriate application server based on service profile matching and route decisions. [1][2]

**Network functions and interfaces.** The S-CSCF and the Application Server via the ISC interface. [1][2]

**Message flow.**  
1. UE -> S-CSCF: SIP INVITE request (with public user identity, SDP, and optional unauthenticated ICSI value) [43][1][2]  
2. S-CSCF -> Representative AS: SIP INVITE request (with public user identity and service content) [43]  
3. Representative AS -> AS#1: SIP INVITE request (with user allocation information; if no allocation, allocates one) [43]  
5. UE -> S-CSCF: SIP INVITE request (same dialog) [43]  
6. S-CSCF -> AS#1: SIP INVITE request (via Route information in request) [43]  

**Mechanisms.** The S-CSCF determines the served user identity from one of the information elements and verifies if the public user identity is barred. If barred, it responds with a 4xx error code. It checks whether the request matches a subscribed service (SDP and content match) and whether any unauthenticated ICSI value is part of the subscribed services and consistent with the request. If the request contains an unauthenticated ICSI value, it is removed. If no unauthenticated ICSI value or it is not part of subscribed services, the S-CSCF may reject the request or proceed without a service identifier or choose one from the subscribed set. If the request is related to an IMS communication service, an authenticated ICSI value is included. The S-CSCF applies initial filter criteria in priority order, forwards the request to the appropriate application server if matched, and if no criteria apply, forwards the request downstream based on route decision. If contact to the application server fails, the S-CSCF uses "default handling" from the filter criteria to determine whether to terminate or continue the call. [1][2]

**Key parameters and conditions.**  
- Public user identity: mandatory; used to determine served user and verify barring status [1][2]  
- SDP and other content: mandatory; used to check subscription service match [1][2]  
- Unauthenticated ICSI value: conditional; if present, must be consistent with subscribed services and SDP content [1][2]  
- Authenticated ICSI value: conditional; included only if request is related to an IMS communication service [1][2]  
- Initial filter criteria: mandatory; stored locally at S-CSCF for registered users; downloaded from HSS for unregistered users [1][2]  
- Route decision: conditional; applied if no initial filter criteria match [1][2]  

**Specifications.** Stage 2: TS 23.218 v18.0.0 (Rel-18) §6.4.1, §6.4.2 [1][2]; Stage 3: TS 24.229 v18.11.0 (Rel-18) §5.1.3.1, §5.1.6.8.1 [44][45]  

**Release and implementation notes.** The handling of initial filter criteria and default behaviour on application server contact failure is operator-dependent. The S-CSCF may reject a request if content does not match a subscribed service, or proceed without a service identifier as an operator option. The use of the "default handling" in case of contact failure is default behaviour if not specified in filter criteria. [1][2]

_Check: 2 line(s) removed; unverified terms: SIP 200 OK response (not found in the sources)._

_Search terms (suggested by the model): IMS Service Request; UE-Initiated Service Request; Service Request Message; Service Request Procedure; SIP INVITE._

### 3.2 Location procedures

**Applicable to this procedure.** The "Location procedures" layer is used in the "Network Requested Service Request Procedure" to initiate and manage the location determination process by invoking services such as Nlmf_Location_DetermineLocation towards the LMF, and Namf_Location_ProvidePositioningInfo towards the AMF, as described in [3] and [4].

**Purpose.** The Location procedures layer enables the retrieval of a current location estimate for a target UE by initiating a sequence of service operations across network functions, including retrieving UE identity, establishing a signalling connection if needed, and requesting location via an LMF. It ensures the location is determined using appropriate positioning methods and is returned to the LCS client with accuracy and quality-of-service information. [3]

**Network functions and interfaces.** The GMLC initiates the request to the UDM via Nudm_UECM_Get; the GMLC then invokes Namf_Location_ProvidePositioningInfo to the AMF; the AMF selects an LMF and invokes Nlmf_Location_DetermineLocation to request location; the LMF performs positioning and returns the result to the AMF, which then forwards it to the GMLC. [3]

**Message flow.**  
1. External LCS client -> GMLC: Nudm_UECM_Get service operation (GPSI or SUPI of target UE, QoS, UE unaware indication, Supported GAD shapes) [3]  
2. GMLC -> UDM: Nudm_UECM_Get service operation (GPSI or SUPI of target UE) [3]  
3. UDM -> GMLC: Nudm_UECM_Get Response (network addresses of current serving AMF) [3]  
4. GMLC -> AMF: Namf_Location_ProvidePositioningInfo service operation (SUPI, client type, QoS, UE unaware indication, Supported GAD shapes) [3]  
5. AMF -> UE (if UE in CM_IDLE and UE unaware indication not included): Network triggered Service Request procedure (as defined in clause 4.2.3.3 of TS 23.502) [3]  
6. AMF -> LMF: Nlmf_Location_DetermineLocation service operation (LCS Correlation identifier, serving cell identity of Primary Cell, Primary Cell in Secondary RAN node if available, client type, UE supports LPP indication, QoS, UE Positioning Capability, UE unaware indication, Supported GAD shapes, AMF identity if procedures in 6.11.1 or 6.11.2 are used)   
7. LMF -> AMF: Nlmf_Location_DetermineLocation Response (LCS Correlation identifier, location estimate, age, accuracy, positioning method, timestamp)   
8. AMF -> GMLC: Namf_Location_ProvidePositioningInfo Response (location estimate, age, accuracy, positioning method, timestamp)   
9. GMLC -> External LCS client: Location service response (location estimate, age, accuracy, positioning method, timestamp, indication of accuracy satisfaction, pseudonym if resolved, charging information, privacy verification result) [46]

**Mechanisms.** The layer relies on the Nudm_UECM_Get service operation to retrieve the serving AMF address from the UDM, enabling routing to the correct AMF. It uses the Namf_Location_ProvidePositioningInfo service operation to initiate the location request from the GMLC to the AMF. The Nlmf_Location_DetermineLocation service operation is used by the AMF to request location from the LMF, which performs actual positioning using methods defined in clauses 6.11.1, 6.11.2, or 6.11.3. The LMF may use the Namf_Communication_N1N2MessageTransfer service operation to request positioning messages to the UE or to the NG-RAN node. The layer uses UE unaware indication to determine whether to initiate a network-triggered Service Request or skip location steps. [3][47]

**Key parameters and conditions.**  
- GPSI or SUPI: mandatory; identifies the target UE [3]  
- UE unaware indication: optional; if present, skips steps 5–9 when UE is in CM_IDLE or RRC_INACTIVE [3]  
- Maximum Target UE Number: conditional; if exceeded, GMLC rejects request and skips steps 2–10 [3]  
- QoS, Supported GAD shapes: optional; may be included in service operations [3]  
- UE Positioning Capability: optional; may be included in service operations and stored in UE context [3][47]  
- LCS Correlation identifier: mandatory; used to correlate location requests and responses   
- Serving cell identity: mandatory; includes Primary Cell in Master RAN node and Secondary RAN node if available   
- AMF identity: conditional; included only if procedures in 6.11.1 or 6.11.2 are used   

**Specifications.** Stage 2: TS 23.273 v18.12.0 (Rel-18) §6.1.1, §6.1.2, §6.3.1; Stage 3: TS 24.501 (N1 NAS), TS 29.503 (Nudm_UECM_Get), TS 29.518 (Namf_Communication_N1N2MessageTransfer), TS 38.413 (NGAP), TS 23.502 (Network triggered Service Request, clause 4.2.3.3). [3][48][47][46]

**Release and implementation notes.** The procedure is defined for Rel-18 and includes backward compatibility via Nudm_SDM_Get for Rel-15 UDMs. The use of UE unaware indication and RRC state information is conditional and depends on AMF configuration or NG

_Search terms (suggested by the model): 3GPP TS 24.501; 3GPP TS 24.502; 3GPP TS 24.503; 3GPP TS 24.504; 3GPP TS 24.505._

## 4 Operations and management layer procedures

**Not applicable, according to the indexed specifications.** no text in the mapped specifications relates this layer to the procedure (nearest distance 1.01)

Searched: TS 23.501 v18.12.0 §5.25; TS 28.541 v18.15.0; TS 28.550 v18.6.0; TS 28.552 v18.12.0; TS 28.554 v18.9.0; TS 32.401 v18.0.0; TS 32.404 v18.3.0; TS 32.432 v18.0.0; TS 32.436 v18.0.0; TS 36.314 v18.0.0; TS 38.314 v18.0.0.

## 5 Charging procedures

**Not applicable, according to the indexed specifications.** The sources describe charging procedures related to quota creation, updates, notifications, and release, but none of these are linked to or part of the "Network Requested Service Request Procedure" which focuses on service request initiation and network setup, without any mention of charging being triggered or used in this specific procedure.

Searched: TS 23.203 v18.0.0; TS 23.501 v18.12.0 §5.12; TS 23.502 v18.14.0 §4.16.8; TS 23.502 v18.14.0 §4.4.4; TS 23.503 v18.12.0; TS 29.244 v18.10.0; TS 32.240 v18.9.0; TS 32.291 v18.13.0; TS 32.298 v18.10.0; TS 32.299 v18.0.0.

## 6 Legal intercept procedures

**Not applicable, according to the indexed specifications.** no text in the mapped specifications relates this layer to the procedure (nearest distance 1.02)

Searched: TS 23.501 v18.12.0 §5.2.7.

## Sources

[1] TS 23.218 v18.0.0 (Rel-18) §6.4.1 S-CSCF handling of UE-originating requests, registered user  
[2] TS 23.218 v18.0.0 (Rel-18) §6.4.2 S-CSCF handling of UE-originating requests, unregistered user  
[3] TS 23.273 v18.12.0 (Rel-18) §6.1.1 5GC-MT-LR procedure for the regulatory location service, step 1,2,3,4,5,6,7  
[4] TS 23.273 v18.12.0 (Rel-18) §6.1.1 5GC-MT-LR procedure for the regulatory location service, step 8,9,10,11  
[5] TS 36.300 v18.8.0 (Rel-18) §10.1.5.0 General  
[6] TS 38.321 v18.10.0 (Rel-18) §5.1.1 Random Access procedure initialization  
[7] TS 36.321 v18.5.0 (Rel-18) §5.1.1 Random Access Procedure initialization  
[8] TS 38.300 v18.11.0 (Rel-18) §9.2.6 Random Access Procedure  
[9] TS 38.321 v18.10.0 (Rel-18) §5.1.6 Completion of the Random Access procedure  
[10] TS 38.300 v18.11.0 (Rel-18) §9.2.2.1 Overview  
[11] TS 38.300 v18.11.0 (Rel-18) §9.2.5 Paging  
[12] TS 38.331 v18.11.0 (Rel-18) – RRCSetupRequest  
[13] TS 38.331 v18.11.0 (Rel-18) – RRCSetup  
[14] TS 38.331 v18.11.0 (Rel-18) – RRCSetupComplete  
[15] TS 36.300 v18.8.0 (Rel-18) §19.2.1.3 Initial Context Setup Function  
[16] TS 36.413 v18.4.0 (Rel-18) §8.3.1.1 General  
[17] TS 38.413 v18.11.0 (Rel-18) §8.3.1.1 General  
[18] TS 36.413 v18.4.0 (Rel-18) §8.6.2.1 Initial UE Message  
[19] TS 36.300 v18.8.0 (Rel-18) §19.2.2.3 Initial Context Setup procedure  
[20] TS 38.413 v18.11.0 (Rel-18) §8.5.1.2 Successful Operation  
[21] TS 24.501 v18.14.0 (Rel-18) §5.6.1.1 General  
[22] TS 24.501 v18.14.0 (Rel-18) §5.6.2.2.1 General  
[23] TS 24.501 v18.14.0 (Rel-18) §5.6.1.2.1 UE is not using 5GS services with control plane CIoT 5GS optimization  
[24] TS 24.301 v18.9.0 (Rel-18) §8.2.25 Service request  
[25] TS 29.502 v18.12.0 (Rel-18) §5.2.2.3.2.2 Activation of User Plane connectivity of a PDU session, step 1,2a  
[26] TS 29.502 v18.12.0 (Rel-18) §5.2.2.3.2.1 General  
[27] TS 23.501 v18.12.0 (Rel-18) §5.6.13 Always-on PDU session  
[28] TS 23.503 v18.12.0 (Rel-18) §5.3.2 Interactions between PCF and SMF  
[29] TS 29.512 v18.13.0 (Rel-18) §4.2.2.1 General  
[30] TS 29.512 v18.13.0 (Rel-18) §4.2.3.1 General  
[31] TS 29.512 v18.13.0 (Rel-18) §4.2.4.1 General  
[32] TS 29.512 v18.13.0 (Rel-18) §4.2.6.1 General  
[33] TS 29.512 v18.13.0 (Rel-18) §4.2.4.2 Requesting the update of the Session Management related policies  
[34] TS 23.501 v18.12.0 (Rel-18) §5.8.2.10 UP Tunnel Management  
[35] TS 29.274 v18.8.0 (Rel-18) .1 Downlink Data Notification  
[36] TS 29.244 v18.10.0 (Rel-18) §5.18.1 General  
[37] TS 23.503 v18.12.0 (Rel-18) §4.3.3.2.2 QoS control at QoS Flow level  
[38] TS 23.501 v18.12.0 (Rel-18) §5.7.1.1 QoS Flow  
[39] TS 38.300 v18.11.0 (Rel-18) §12.1 Overview  
[40] TS 38.300 v18.11.0 (Rel-18) §A.5 Release of QoS Flow with Explicit Signalling, step 0,1,2,3,4,5,6  
[41] TS 29.244 v18.10.0 (Rel-18) §5.4.4 QoS Control  
[42] TS 29.513 v18.9.0 (Rel-18) §B.4.2 QoS Flow Release/Loss  
[43] TS 23.228 v18.12.0 (Rel-18) §J.2.2 Procedures related to Representative AS, step 1,2,3,4,8,9  
[44] TS 24.229 v18.11.0 (Rel-18) §5.1.3.1 Initial INVITE request  
[45] TS 24.229 v18.11.0 (Rel-18) §5.1.6.8.1 General  
[46] TS 23.273 v18.12.0 (Rel-18) §6.1.2 5GC-MT-LR Procedure for the commercial location service, step 19,20,21,22,23,24  
[47] TS 23.273 v18.12.0 (Rel-18) §6.2 5GC-MO-LR Procedure  
[48] TS 23.271 v18.0.0 (Rel-18) §9.1.1 Common MT-LR procedure in PS and CS domain  
[IM] Interface map (input/spec_structure.yaml)  

_Citation check: 8 citation(s) to non-existent sources were removed._
