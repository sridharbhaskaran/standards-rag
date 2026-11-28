# PDU Session Establishment Procedure: structured explanation

**Release:** all indexed releases · **Model:** qwen3:4b-instruct-2507-q4_K_M · **Generated:** 2026-11-28 20:12

> Each section covers one layer of the 3GPP procedure layout. Statements cite the numbered sources at the end. This text is machine-generated: check it against the cited clauses before relying on it.

## Layout coverage

| Section | Layer | Applicability | Status |
|---|---|---|---|
| 1.1 | access stratum procedure (radio access procedure) > physical layer access setup and MAC setup procedures | Always | Not found in the retrieved text |
| 1.2 | access stratum procedure (radio access procedure) > RAN layer 2 procedures | Always | Explained |
| 1.3 | access stratum procedure (radio access procedure) > RRC procedures | Always | Explained |
| 1.4 | access stratum procedure (radio access procedure) > RAN to core interface procedure | Always | Explained |
| 1.5 | access stratum procedure (radio access procedure) > CU-DU Split NGRAN Procedures | Always | Explained |
| 2.1.1 | non access stratum procedure > mobility management procedure > access and authentication | Always | Explained |
| 2.1.2 | non access stratum procedure > mobility management procedure > registration | Always | Not found in the retrieved text |
| 2.1.3 | non access stratum procedure > mobility management procedure > mobility | Always | Not found in the retrieved text |
| 2.1.4 | non access stratum procedure > mobility management procedure > event exposure | Always | Not found in the retrieved text |
| 2.2.1.1 | non access stratum procedure > session management procedures > control path > session setup | Always | Explained |
| 2.2.1.2 | non access stratum procedure > session management procedures > control path > session policy | Always | Explained |
| 2.2.1.3 | non access stratum procedure > session management procedures > control path > event exposure | Always | Explained |
| 2.2.2.1 | non access stratum procedure > session management procedures > data path > GTPU tunnel setup | Always | Explained |
| 2.2.2.2 | non access stratum procedure > session management procedures > data path > QoS | Always | Explained |
| 2.2.2.3 | non access stratum procedure > session management procedures > data path > policy enforcement | Always | Explained |
| 2.3 | non access stratum procedure > 5G core network service interfaces | Always | Not found in the retrieved text |
| 3.1 | service layer procedure > ims service layer procedures | **Applicable** | Explained |
| 3.2 | service layer procedure > Location procedures | **Not applicable** | Not applicable |
| 4 | operations and management layer procedures | **Applicable** | Explained |
| 5 | charging procedures | **Applicable** | Explained |
| 6 | legal intercept procedures | **Not applicable** | Not applicable |

_Applicability: "Always" layers take part in every system procedure; the others are selectively applicable and are decided per procedure from the retrieved specifications._

_"Not applicable" means the indexed specifications do not show the layer taking part. A layer defined mainly in specifications that are not indexed (for example charging in TS 32.255, lawful interception in TS 33.127 and TS 33.128) can be reported as not applicable although it applies. Index those specifications and map them to the layer to decide it properly._

## Selectively applicable layers

- **3.1 Ims service layer procedures:** **Applicable to this procedure.** The ims service layer procedures are relied upon in the PDU Session Establishment Procedure to ensure that a 5GS PDU session and a QoS flow for SIP signalling are available, with the UE setting the IM CN Subsystem Signalling Flag in the PDU SESSION ESTABLISHMENT REQUEST message to indicate SIP signalling, as specified in [1].
- **3.2 Location procedures:** **Not applicable, according to the indexed specifications.** The Location procedures layer is not involved in the PDU Session Establishment Procedure as the sources describe it only in the context of emergency sessions or regulatory services, and do not indicate any direct role in establishing a PDU session.
- **4 Operations and management layer procedures:** **Applicable to this procedure.** The operations and management layer procedures support the PDU Session Establishment Procedure by managing the setup and monitoring of PDU session resources, including the transmission of PDU Session Establishment Request and Response messages, and tracking success and failure cases via performance measurements [2].
- **5 Charging procedures:** **Applicable to this procedure.** The charging procedures layer, specifically through the Nchf_ConvergedCharging_Create and Nchf_ConvergedCharging_Notify operations, is used in the PDU Session Establishment Procedure to request initial charging resources and notify updates or termination of charging, as defined in [3] and [4].
- **6 Legal intercept procedures:** **Not applicable, according to the indexed specifications.** no text in the mapped specifications relates this layer to the procedure (nearest distance 1.05)

## 1 Access stratum procedure (radio access procedure)

### 1.1 Physical layer access setup and MAC setup procedures

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 36.300 v18.8.0; TS 38.300 v18.11.0; TS 36.211 v18.0.2; TS 36.212 v18.1.0; TS 36.213 v18.4.0; TS 36.214 v18.1.0; TS 36.321 v18.5.0; TS 38.211 v18.10.0; TS 38.212 v18.8.0; TS 38.213 v18.9.0; TS 38.214 v18.11.0; TS 38.215 v18.5.0; TS 38.321 v18.10.0. Note: the retrieved text does not describe this layer for the procedure.

### 1.2 RAN layer 2 procedures

**Purpose.** The RAN layer 2 procedures in the PDU Session Establishment Procedure enable the configuration of data radio bearers (DRBs) and the establishment of QoS flow to DRB mapping rules between the UE and gNB, ensuring that user plane data can be transmitted according to QoS requirements. These procedures support both reflective and explicit mapping of QoS flows to DRBs, and they facilitate the setup of DRBs in response to NAS signaling from the AMF. [5]

**Network functions and interfaces.** The entities involved are the UE, gNB, and AMF. The procedure operates over the NG-C interface (N2) between AMF and gNB, and over the Uu interface between UE and gNB. The RAN layer 2 procedures are executed within the RRC layer of the UE and gNB. [5][6]

**Message flow.**  
1. AMF -> gNB: PDU SESSION RESOURCE SETUP REQUEST (includes NAS message with QoS information) [5]  
2. gNB -> UE: RRCReconfiguration (includes DRB configuration and QFI to DRB mapping rules, and NAS message) [5]  
3. UE -> gNB: RRCReconfiguration Complete [5]  
4. gNB -> AMF: PDU SESSION RESOURCE SETUP RESPONSE [5]

**Mechanisms.** The RAN layer 2 procedures rely on RRC signaling to configure DRBs and establish QoS flow to DRB mapping rules. The RRCReconfiguration message is used to signal the DRB configuration and the QFI to DRB mapping rules to the UE, enabling the UE to establish the appropriate data bearers and apply QoS rules. Reflective mapping allows the UE to monitor downlink QFI and apply the same mapping in the uplink, while explicit configuration allows the UE to apply a mapping rule directly signaled via RRC. The UE applies the latest update of the mapping rules regardless of the method used. [7] The RRCReconfiguration Complete message confirms successful UE-side configuration and readiness to transmit data over the DRBs. [5]

**Key parameters and conditions.**  
- QFI (QoS Flow Identifier): mandatory; signaled in downlink over Uu when reflective mapping is enabled or when NG-RAN intends to use it; optional if neither NG-RAN nor NAS intends to use reflective mapping. [7]  
- DRB (Data Radio Bearer): mandatory; configured in RRCReconfiguration for each PDU session; a default DRB may be configured for a PDU session if no explicit mapping is defined. [7]  
- Mapping rule update: mandatory; when updated, the UE sends an end marker on the old bearer. [7]  
- Default DRB: conditional; applied only if incoming uplink packets do not match any existing RRC-configured or reflective mapping rule. [7]

**Specifications.** Stage 2 TS 38.300 v18.11.0 (Rel-18) §A.1 [5], §16.3.4.4 [6], §12.1 [7], §16.12.5.1 [8], §A.4 [9]. Stage 3 TS 38.413 defines the NGAP messages and RRC signaling procedures. [6][7]

**Release and implementation notes.** The procedure is defined in all indexed releases of TS 38.300. QFI marking over Uu is optional, while QFI marking over NG-U is always present. The NG-RAN may map multiple QoS flows (including GBR and non-GBR) to a single DRB, but optimization mechanisms are outside the scope of standardization. [7] The use of reflective mapping is conditional on the NG-RAN and NAS indicating intent to use it. [7]

_Search terms (suggested by the model): RRCSetupRequest; RRCSetupResponse; PDU Session Establishment Request; PDU Session Establishment Response; RRCReleaseRequest._

### 1.3 RRC procedures

**Purpose.** The RRC procedures layer establishes and configures the RRC connection to enable the creation of a PDU session by configuring data radio bearers (DRBs) and delivering NAS messages to the UE. It facilitates the setup of radio resource configuration and QoS-related parameters required for data transmission. [5]

**Network functions and interfaces.** The entities involved are the UE, gNB, and AMF. The procedure operates through the N2 interface (NGAP) between AMF and gNB, and the N1 interface (NAS) between AMF and UE. [5]

**Message flow.**  
1. gNB -> UE: RRCReconfiguration (including DRB configuration and NAS message) [10]  
2. UE -> gNB: RRCSetupComplete [11]

**Mechanisms.** The RRCReconfiguration message is used to configure at least one DRB and deliver NAS messages to the UE, enabling the establishment of a PDU session. It is sent from the network to the UE over SRB1 or SRB3 using AM RLC-SAP on DCCH. The RRCSetupComplete message confirms successful completion of RRC connection establishment and is sent from UE to gNB over SRB1 using AM RLC-SAP on DCCH. These mechanisms ensure that the UE is properly configured for data transmission and that the RRC connection is successfully established. [12][11][10]

**Key parameters and conditions.**  
- DRB configuration: mandatory; must include at least one DRB for the new PDU session. [5]  
- NAS message: mandatory; includes QoS-related information to be delivered to the UE. [5]  
- RRCReconfiguration: conditional on the need for measurement configuration, mobility control, or radio resource configuration; optional extensions may be included. [10]  
- RRCSetupComplete: mandatory upon successful RRC connection establishment. [11]

**Specifications.** Stage 2 TS 38.300 v18.11.0 §A.1 defines the message flow for PDU session establishment, including the role of RRC procedures. Stage 3 TS 38.331 v18.11.0 defines the RRCSetupRequest, RRCReconfiguration, RRCSetupComplete, and RRCRelease messages and their parameters. [5][12][10][11][10]

**Release and implementation notes.** The procedure is defined in Release 18. QFI marking over Uu is optional, while QFI marking over NG-U is always present. The use of non-critical extensions and optional parameters (e.g., dedicatedSIB1-Delivery, masterKeyUpdate) allows for future enhancements and flexibility, but their inclusion is conditional. [5][10]

_Search terms (suggested by the model): RRCSetupRequest; RRCSetupResponse; RRCReconfiguration; RRCRelease; RRCSetupComplete._

### 1.4 RAN to core interface procedure

**Purpose.** The RAN to core interface procedure in the PDU Session Establishment Procedure assigns resources on the Uu and NG-U interfaces for one or more PDU sessions and sets up corresponding DRBs for a given UE. It enables the NG-RAN node to configure NG-RAN resources based on the AMF's request and establishes the necessary transport and QoS flow mappings. [13]

**Network functions and interfaces.** The AMF (Network Function) initiates the procedure by sending a message to the gNB (NG-RAN node) via the N2 NGAP interface. The gNB then communicates with the UE through the RRC layer. [IM]

**Message flow.**  
1. AMF -> gNB: PDU SESSION RESOURCE SETUP REQUEST message (PDU Session Resources To Be Setup List IE) [14]  
2. gNB -> UE: RRCReconfiguration message (including DRB configuration and NAS message) [5]  
3. UE -> gNB: RRCReconfiguration Complete message [5]  
4. gNB -> AMF: PDU SESSION RESOURCE SETUP RESPONSE message (PDU Session Resource Setup Response Transfer IE) [15]

**Mechanisms.** The procedure relies on the PDU SESSION RESOURCE SETUP REQUEST message to initiate resource setup, which includes the PDU Session Resources To Be Setup List IE with at least one PDU session resource. Upon reception, the gNB allocates NG-RAN resources over Uu and NG-U and establishes at least one DRB for each accepted QoS flow not associated with an MBS QoS flow. The NG-RAN node stores the UL NG-U UP TNL Information IE as the uplink termination point for user plane data and may allocate additional NG-U transport bearers for split PDU sessions if the Additional UL NG-U UP TNL Information IE is included. If the Security Indication IE is set to "required", the NG-RAN node performs user plane integrity or ciphering and rejects the setup if it cannot perform these operations. If set to "preferred", it performs protection if supported and notifies the result via Integrity Protection Result IE or Confidentiality Protection Result IE. These mechanisms ensure secure, reliable, and correctly mapped QoS flow and DRB setup for the PDU session. [14][15][14]

**Key parameters and conditions.**  
- PDU Session Resources To Be Setup List: mandatory; contains at least one PDU session resource to setup [16]  
- UL NG-U UP TNL Information at UPF: mandatory; specifies the UPF endpoint for uplink data delivery [16]  
- Security Indication IE: optional; if present, determines whether integrity or confidentiality protection is required or preferred [14]  
- PDU Session Type IE: mandatory; if set to "ethernet", header compression may be performed; if set to "unstructured", header compression is not performed [14]  
- Network Instance IE: optional; ignored if Common Network Instance IE is present [16]  
- Additional UL NG-U UP TNL Information at UPF List: optional; used for split PDU sessions with additional transport bearers [16]  
- Redundant PDU Session Information IE: optional; if present, enables setup of redundant user plane and may include Global RAN Node ID of Secondary NG-RAN Node IE [15]  

**Specifications.** Stage 2: TS 38.300 v18.11.0 (Rel-18) §A.1; Stage 3: TS 38.413 v18.11.0 (Rel-18) §8.2.1.1, §8.2.1.2 [13][14][15][14][16]

**Release and implementation notes.** The behavior for header compression is conditional on PDU Session Type IE value ("ethernet" or "unstructured"). The handling of redundant PDU sessions and security protection is implementation-dependent when set to "preferred" or when supported. The NG-RAN node may perform pre-emption for QoS flows, and the use of redundant transport bearers is optional and supported only if specified. [15][14][16]

_Search terms (suggested by the model): PDU Session Establishment Request; PDU Session Establishment Accept; PDU Session Establishment Reject; PDU Session Resource Setup; PDU Session Resource Setup Success._

### 1.5 CU-DU Split NGRAN Procedures

**Purpose.** The CU-DU Split NGRAN Procedures layer enables the establishment of PDU session resources by coordinating between the 5GC and the NG-RAN, including the allocation of DRBs and the setup of transport tunnels over NG-U, with support for network slice-aware QoS policies. [5][6]

**Network functions and interfaces.** The AMF (5GC) communicates with the gNB (NG-RAN) via the N2 interface (NGAP) to initiate and confirm PDU session resource setup. [5][6]

**Message flow.**  
1. AMF -> gNB: PDU SESSION RESOURCE SETUP REQUEST (including NAS message with QoS information) [5]  
2. gNB -> UE: RRCReconfiguration (including DRB configuration and QFI to DRB mapping rules) [5]  
3. UE -> gNB: RRCReconfiguration Complete [5]  
4. gNB -> AMF: PDU SESSION RESOURCE SETUP RESPONSE [5]  

**Mechanisms.** The layer relies on the PDU Session Resource Setup procedure over NG-C to allocate PDU session resources, with the gNB confirming resource establishment via a PDU Session Resource Setup Response message. This mechanism ensures that the 5GC is notified of successful resource allocation and enables QoS policy enforcement per network slice. [6] The layer also uses RRCReconfiguration to configure DRBs and establish QFI to DRB mapping rules, enabling the UE to manage data flows according to QoS requirements. [5]  

**Key parameters and conditions.**  
- PDU Session ID: mandatory; identifies the session being established. [5][17]  
- sNSSAI: mandatory; specifies the network slice for QoS policy application. [6]  
- DRB-To-Setup-List-NG-RAN: mandatory; defines the DRBs to be established for the PDU session. [17]  
- QoS Flow List: conditional; included in PDU Session To Notify List when QoS flows are established. [18]  
- Existing Allocated NG DL UP Transport Layer Information: optional; if present, allows re-use of existing transport resources. [18]  

**Specifications.** Stage 2 TS 38.300 v18.11.0 §A.1 and §16.3.4.4; Stage 3 TS 38.413 [19] for NGAP message definitions and protocol interactions. [5][6][18][17]  

**Release and implementation notes.** The procedure supports network slice-aware PDU session setup, with QoS policies applied at the PDU session level. The use of QFI marking over Uu is optional, while QFI marking over NG-U is always present. [5] The establishment of transport tunnels and bearer contexts is handled by the gNB-CU-UP and gNB-CU-CP, but these details are not part of the CU-DU Split NGRAN Procedures layer as defined in the sources. [19]

_Search terms (suggested by the model): PDU Session Establishment Request; PDU Session Establishment Response; N3IWF Setup; N3IWF Setup Response; PDU Session Resource Allocation._

## 2 Non access stratum procedure

### 2.1 Mobility management procedure

#### 2.1.1 Access and authentication

**Purpose.** This layer ensures that the UE and AMF authenticate each other and establish a secure context for the PDU session, particularly in emergency scenarios, by performing authentication and initiating security mode control procedures when required. [20] It enables the use of a secure communication channel for NAS, RRC, and UP traffic during PDU session establishment, especially when emergency services are involved. [20]

**Network functions and interfaces.** The AMF and the UE interact via the N1 NAS (5GMM / 5GSM) interface. [IM]

**Message flow.**  
1. AMF -> UE: SECURITY MODE COMMAND (<selected 5GS ciphering and integrity algorithms>, <ngKSI>, <replayed security capabilities>) [21]  
2. UE -> AMF: AUTHENTICATION FAILURE (5GMM cause #71) [22]  
3. UE -> AMF: AUTHENTICATION RESPONSE (EAP-response message) [22]  
4. UE -> AMF: AUTHENTICATION FAILURE (5GMM cause #20, #21, #26) [23]  
5. AMF -> UE: SECURITY MODE COMMAND (<selected 5GS ciphering and integrity algorithms>, <ngKSI>, <replayed security capabilities>) [21]  

**Mechanisms.** The access and authentication layer relies on the authentication procedure between the UE and AMF, which may involve EAP-based authentication or a primary authentication and key agreement procedure. [20] If authentication fails, the UE and AMF may still proceed with emergency bearer setup using NULL ciphering and integrity algorithms if the network policy allows unauthenticated emergency sessions. [20] The security mode control procedure is initiated by the AMF to establish a secure context, and the UE accepts the security context even upon authentication failure in emergency scenarios. [20] The AMF may skip primary authentication if the UE is already registered and the current security context is valid. [21] The UE continues using the current security context even after authentication failure, ensuring continuity of emergency service access. [20]

**Key parameters and conditions.**  
- ngKSI: conditional; set to "000" if the AMF selects 5G-IA0 and 5G-EA0 for emergency sessions; otherwise, indicates a mapped or native security context. [21]  
- Selected 5GS ciphering and integrity algorithms: mandatory; included in the SECURITY MODE COMMAND message when the AMF initiates security mode control. [21]  
- Replay of security capabilities: mandatory; includes UE’s NAS, RRC, and UP ciphering and integrity capabilities, and target network capabilities. [21]  
- 5GMM cause #71: conditional; used when authentication failure occurs during emergency PDU session establishment. [22]  

**Specifications.** Stage 2 TS 33.501 v18.12.0 (Rel-18) §10.2.1.3; Stage 3 TS 24.501 v18.14.0 (Rel-18) §5.4.1.3.7, §5.4.2.2, §5.4.1.2.4. [23][20][21][22]

**Release and implementation notes.** The behavior during authentication failure in emergency scenarios is defined for Rel-18, and the AMF may choose to proceed with emergency bearer setup using NULL algorithms if the network policy allows unauthenticated emergency sessions. [20] The process for generating the locally stored KAMF is implementation dependent. [21] The handling of URSP provisioning and UE policy container exchange is outside the scope of this layer and is governed by other specifications. [24]

_Search terms (suggested by the model): 3GPP TS 23.501; 3GPP TS 24.501; 3GPP TS 29.501; 3GPP TS 24.502; 3GPP TS 24.503._

#### 2.1.2 Registration

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0; TS 23.272 v18.0.0; TS 23.316 v18.7.0; TS 23.402 v18.3.0; TS 23.501 v18.12.0 §5.3.2; TS 23.501 v18.12.0 §5.3.3; TS 23.502 v18.14.0 §4.12.2; TS 23.502 v18.14.0 §4.2.2; TS 24.301 v18.9.0; TS 24.302 v18.7.0; TS 24.501 v18.14.0 §5.5; TS 24.502 v18.8.0; TS 29.273 v18.6.0; TS 29.503 v18.13.0; TS 29.507 v18.8.0; TS 29.518 v18.15.0; TS 36.413 v18.4.0; TS 38.413 v18.11.0. Search terms (suggested by the model): 3GPP TS 24.501; 3GPP TS 24.502; 3GPP TS 24.503; 3GPP TS 24.504; 3GPP TS 24.505. Note: the retrieved text does not describe this layer for the procedure.

#### 2.1.3 Mobility

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.216 v18.0.0; TS 23.272 v18.0.0; TS 23.402 v18.3.0; TS 23.501 v18.12.0 §5.3.4; TS 23.502 v18.14.0 §4.2.3; TS 23.502 v18.14.0 §4.8; TS 23.502 v18.14.0 §4.9; TS 24.301 v18.9.0; TS 24.302 v18.7.0; TS 24.501 v18.14.0 §5.3.4; TS 24.501 v18.14.0 §5.6; TS 29.274 v18.8.0; TS 29.507 v18.8.0; TS 29.518 v18.15.0; TS 36.300 v18.8.0; TS 36.304 v18.5.0; TS 36.331 v18.11.0; TS 36.413 v18.4.0; TS 36.423 v18.4.0; TS 37.340 v18.7.0; TS 38.300 v18.11.0; TS 38.304 v18.6.0; TS 38.331 v18.11.0; TS 38.413 v18.11.0; TS 38.423 v18.9.0; TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0. Search terms (suggested by the model): PDU Session Establishment Request; PDU Session Establishment Accept; PDU Session Establishment Reject; PDU Session Resource Setup; PDU Session Resource Setup Success. Note: the retrieved text does not describe this layer for the procedure.

#### 2.1.4 Event exposure

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0; TS 29.517 v18.11.0. Search terms (suggested by the model): Event Exposure for PDU Session Establishment; PDU Session Establishment Request; PDU Session Establishment Response; PDU Session Resource Allocation; PDU Session Establishment Success/Failure Notification. Note: the retrieved text does not describe this layer for the procedure.

### 2.2 Session management procedures

#### 2.2.1 Control path

##### 2.2.1.1 Session setup

**Purpose.** The session setup layer in the PDU Session Establishment Procedure enables the establishment of a new PDU session or the transfer of an existing one between access types, by initiating a request from the UE and processing it at the SMF to determine connectivity with the requested DNN. It ensures that the session type, authentication, and QoS parameters are properly communicated and validated. [25]

**Network functions and interfaces.** The UE initiates the procedure via the N1 NAS interface to the AMF, and the SMF acts as the central session management entity that processes the request and responds through the N11 interface to the AMF. The SMF communicates with the AMF via the N11 Namf_Communication interface to obtain DNN or S-NSSAI information and to receive onboarding or handover indications. [IM]

**Message flow.**  
1. UE -> SMF: PDU SESSION ESTABLISHMENT REQUEST (PDU session ID, PTI, PDU session type, DNN, request type, S-NSSAI, SM PDU DN request container IE or Service-level-AA container IE) [25]  
2. SMF -> UE: PDU SESSION ESTABLISHMENT REJECT (5GSM cause IE) [26]  
3. SMF -> UE: PDU SESSION ESTABLISHMENT ACCEPT (Authorized QoS rules IE, Authorized QoS flow descriptions IE, Mapped EPS bearer contexts IE) [27]  

**Mechanisms.** The PDU SESSION ESTABLISHMENT REQUEST message is used by the UE to initiate a session setup, including parameters such as PDU session type, DNN, and PTI, and may include authentication containers if required by policy. The SMF evaluates the request to determine if connectivity with the requested DNN is possible, and if so, sends a PDU SESSION ESTABLISHMENT ACCEPT message with authorized QoS rules and flow descriptions. If connectivity is rejected, the SMF sends a PDU SESSION ESTABLISHMENT REJECT message with a 5GSM cause value indicating the reason. The mechanism of QoS rule validation ensures that the number of packet filters does not exceed the UE’s supported limit. [26][25][27]

**Key parameters and conditions.**  
- PDU session ID: mandatory; must be unique and not in use by another session; UE allocates it, except when "PDU session identity value 15" is reserved for N5CW device requests. [25]  
- PTI: mandatory; must be a value not currently used; allocated by the UE. [25]  
- PDU session type: mandatory; set to "IPv4", "IPv6", "IPv4v6", "Ethernet", or "Unstructured" based on UE configuration or URSP rules. [25]  
- DNN: optional; if not included, SMF uses default DNN; must be supported by subscription or configuration. [25]  
- S-NSSAI: optional; included when transferring an existing session or in roaming scenarios; must be in allowed NSSAI for target access. [25]  
- SM PDU DN request container IE or Service-level-AA container IE: conditional; included if authentication and authorization by external DN is required due to local policy. [25]  
- Request type: conditional; set to "existing PDU session" for handover or transfer; must match session state. [25]  

**Specifications.** Stage 3 TS 24.501 v18.14.0 (Rel-18) §6.4.1.2 (UE-requested PDU session establishment procedure initiation), §6.4.1.3 (UE-requested PDU session establishment procedure accepted by the network), §6.4.1.4.1 (General), and §6.4.1.6 (Abnormal cases). [26][25][25][25][27]

**Release and implementation notes.** The 5GSM cause values are defined in [26] and applied based on DNN and PDU session type constraints; implementation may vary in handling emergency PDU sessions and QoS flow mapping. The UE may retransmit the PDU SESSION ESTABLISHMENT REQUEST message under specific conditions involving timer expiry and no response. The inclusion of authorized QoS flow descriptions is conditional on specific QoS flow characteristics and is implementation-dependent outside the defined cases. [26][25][28]

_Search terms (suggested by the model): PDU Session Establishment Request; PDU Session Establishment Response; PDU Session Establishment Accept; PDU Session Establishment Reject; PDU Session Establishment Setup._

##### 2.2.1.2 Session policy

**Purpose.** The session policy layer in the PDU Session Establishment Procedure enables the PCF to make authorization and policy decisions for a PDU session, including QoS, charging, and traffic control, and to establish a policy association between the SMF and PCF. It ensures that policy decisions are provided to the SMF as part of service operations and may include subscriptions for specific events such as 5GS Bridge/Router information or application traffic detection. [29]

**Network functions and interfaces.** The PCF (Policy and Charging Function) and the SMF (Session Management Function) interact via the Npcf_SMPolicyControl service operation over the N7 interface. The PCF acts as the policy decision provider, and the SMF acts as the policy consumer. [IM]

**Message flow.**  
1. SMF -> PCF: Npcf_SMPolicyControl_Create service operation (with SmPolicyDecision data structure containing session rules, PCC rules, QoS decisions, charging decisions, traffic control decisions, usage monitoring control decisions, QoS monitoring decisions, conditions, QoS characteristics, reflective QoS timer, policy control request triggers, default charging method, "PDU Session with offline charging only" indication, charging information, P-CSCF Restoration Indication, IP index information, presence reporting area information, TSC user plane node management information, port management information, request of PDU session termination, usage of QoS flow, redundant PDU session indication, VPLMN Specific Offloading Policy, network slice usage control information, and policy provisioning for XR and Interactive Media Services) [30]  
2. PCF -> SMF: Npcf_SMPolicyControl_Create response (containing policy information defined in clause 5.2.5.4 of TS 23.503 ) [29]  
3. PCF -> AF (via callback URI): PduSessionEventNotification (with evNotif attribute indicating PDU_SESSION_STATUS, supi, served UE address (UE IPv4/IPv6 or MAC), status, pcfInfo, dnn, snssai, gpsi) [31]

**Mechanisms.** The session policy layer relies on the Npcf_SMPolicyControl_Create service operation to initiate policy association and provide policy decisions encoded in the SmPolicyDecision data structure, which includes session rules, PCC rules, QoS decisions, and charging decisions. This mechanism enables the PCF to determine and deliver policy decisions to the SMF for enforcement. [30] The layer also relies on the PCF's ability to subscribe to SMF events, such as "5GS Bridge/Router information" notifications, which are included in the Npcf_SMPolicyControl_Create response when the PDU session is potentially impacted by (g)PTP time synchronization or belongs to a 5GS DetNet router. This mechanism allows the PCF to trigger event notifications to the SMF for dynamic policy updates. [29] Additionally, the PCF may invoke Npcf_PolicyAuthorization_Notify to inform the AF about PDU session establishment or termination via a callback URI, enabling application-level traffic detection and management. [31]

**Key parameters and conditions.**  
- SmPolicyDecision: mandatory; contains full description of all policy decisions provided by PCF for the policy association [30]  
- PDU session establishment status: mandatory; indicated in the "status" attribute of the PduSessionEventNotification as "ESTABLISHED" [31]  
- Callback URI: conditional; included in the SM Policy Association if the PCF has a callback URI for a UE; used to trigger notifications to the AF [31]  
- VPLMN Specific Offloading Policy: conditional; included only if applicable [30]  
- Network slice usage control information: optional; not supported in roaming scenarios in this release [30]

**Specifications.** Stage 2: TS 23.502 v18.14.0 (Rel-18) §4.16.4 SM Policy Association Establishment Step 4, 5; Stage 3: TS 29.512 v18.13.0 (Rel-18) §4.2.6.1 General, §4.2.2, §4.2.3.2, §4.2.4, §5.2.5.4; TS 29.514 v18.13.0 (Rel-18) §4.2.5.22 Notification about PDU session established/terminated events; TS 29.513 v18.9.0 (Rel-18) §5.2.2.3 SM Policy Association Modification initiated by the SMF [29][30][31][32][33]

**Release and implementation notes.** In this release, network slice usage control information provisioning/update/removal by the PCF is not supported in roaming scenarios. The feature "ApplicationDetectionEvents" is supported only if the PCF for a UE receives a notification of PDU session establishment via the callback URI. The PCF may include a subscription for "5GS Bridge/Router information" in the Npcf_SMPolicyControl_Create response only if the PDU session is potentially impacted by (g)PTP time synchronization or belongs to a 5GS DetNet router. [29][30][31][33]

_Search terms (suggested by the model): Session-AMF-Initiated-Request; PDU-Session-Establishment-Request; PDU-Session-Establishment-Response; Session-Description-Information; Policy-and- Charging- Control-Information._

##### 2.2.1.3 Event exposure

**Purpose.** The event exposure layer provides notification capabilities to NF service consumers about observed events on a PDU session, including PDU session establishment, by enabling subscription to specific event types and delivering event notifications when those events occur. [34]

**Network functions and interfaces.** The Session Management Function (SMF) acts as the provider of event exposure services, and the service is accessed via the Nsmf_EventExposure API over the N11 reference point, with consumers including AMF, V-SMF, and HTTP/2 SBI clients. [IM]

**Message flow.**  
1. NF service consumer -> SMF: Nsmf_EventExposure_Subscribe (<eventSubs>, <notifUri>, <notifMethod>, <expiry>, <repPeriod>, <ImmeRep>) [35][36]  
2. SMF -> NF service consumer: EventNotification (with event type "PDU_SES_EST", including pduSeId, dnn, pduSessType, ipv4Addr, ipv6Prefixes, snssai) [36][37]

**Mechanisms.** The layer relies on the Nsmf_EventExposure_Subscribe service operation to allow subscription to specific PDU session events, such as PDU session establishment, and on the event types defined in the NsmfEventExposure API, including "PDU_SES_EST", which triggers a notification when a PDU session is established. The "PduSessionStatus" feature enables the inclusion of PDU session status attributes like session ID, DNN, session type, and IP address information in the event notification. [38][36][37]

**Key parameters and conditions.**  
- eventSubs: mandatory; specifies the subscribed events, including "PDU_SES_EST" as a possible value; conditional on feature support (e.g., "PduSessionStatus" feature). [36][37]  
- notifUri: mandatory; identifies the recipient of notifications. [39]  
- notifMethod: optional; defaults to "ON_EVENT_DETECTION" if not supplied; conditional on periodic or one-time reporting. [36][39]  
- ImmeRep: optional; if set to true, requires immediate reporting of current event status if available. [36][39]  
- expiry: optional; indicates subscription expiry time; if included in request, response expiry must be ≤ request expiry. [39]  
- repPeriod: optional; indicates reporting period; only valid if notifMethod is "PERIODIC". [39]  
- pduSeId, dnn, pduSessType, ipv4Addr, ipv6Prefixes, snssai: conditional; included in event notification only if the "PduSessionStatus" feature is supported and the event is "PDU_SES_EST". [36][37]

**Specifications.** Stage 3 TS 29.508 v18.11.0 (Rel-18) §4.1.1, §4.2.3.1, §5.8, §A.2, and §5.6.2.2. [34][35][38][36][39]

**Release and implementation notes.** The feature support for "PduSessionStatus" and other event types is negotiated via extensibility mechanisms in 3GPP TS 29.500 [36], and the inclusion of specific attributes (e.g., IP address, S-NSSAI) in notifications depends on feature support and subscription configuration. [38][36] The notification content for PDU session establishment is defined only when the "PduSessionStatus" feature is supported. [37]

_Search terms (suggested by the model): Event Exposure for PDU Session Establishment; PDU Session Establishment Request; PDU Session Establishment Response; PDU Session Establishment Accept; PDU Session Establishment Reject._

#### 2.2.2 Data path

##### 2.2.2.1 GTPU tunnel setup

**Purpose.** The GTP-U tunnel setup layer establishes user plane tunnels between the AMF and UPF via the N3 interface, enabling data transmission for a PDU session. It ensures that traffic is routed through dedicated GTP-U tunnels over specific interfaces (N3/N9 or S5-U/S8-U/S2b-U) depending on the access network, and supports QoS monitoring via path-level parameters. [40]

**Network functions and interfaces.** The layer involves the AMF and UPF, connected via the N3 interface (GTP-U over UDP), as defined in the interface map. The AMF initiates the setup by providing CN tunnel information to the UPF, which then establishes the GTP-U tunnel. [IM]

**Message flow.**  
1. SMF to AMF: Namf_Communication_N1N2MessageTransfer (PDU Session ID, N2 SM information (PDU Session ID, QFI(s), QoS Profile(s), CN Tunnel Info, S-NSSAI from the Allowed NSSAI or Partially Allowed NSSAI, Session-AMBR, PDU Session Type, User Plane Security Enforcement information, UE Integrity Protection Maximum Data Rate, RSN, PDU Session Pair ID, TL-Container), N1 SM container (PDU Session Establishment Accept ([QoS Rule(s) and associated UL Protocol Description(s) (if available), QoS Flow level QoS parameters if needed for the QoS Flow(s) associated with the QoS rule(s)], selected SSC mode, S-NSSAI(s), UE Requested DNN, allocated IPv4 address, interface identifier, Session-AMBR, selected PDU Session Type, [Reflective QoS Timer] (if available), [P-CSCF address(es)], [Control Plane Only indicator], [Header Compression Configuration], [Always-on PDU Session Granted], [Small Data Rate Control parameters], [Small Data Rate Control Status], [Serving PLMN Rate Control], [PVS FQDN(s) and/or PVS IP address(es)], [Non-3GPP QoS Assistance Information Container]))) [41]

**Mechanisms.** The GTP-U protocol provides packet transmission and reception services between user plane entities, using TEID in the GTP-U header to de-multiplex traffic from multiple remote endpoints. This allows multiplexing of different users, protocols, and QoS levels, enabling efficient routing of PDU session traffic across the network. The GTP-U tunnel supports multiple remote endpoints and interface types (e.g., N3/N9 or S5-U/S8-U/S2b-U), which are used to establish distinct tunnels for different access networks in a multi-access PDU session. [42]

**Key parameters and conditions.**  
- CN Tunnel Info: mandatory; contains tunnel information related to UPFs terminating N3, and may include redundancy tunnel information if two CN Tunnel Info are provided. [41]  
- QFI(s), QoS Profile(s), Session-AMBR, PDU Session Type: mandatory; provided in N2 SM information to the AMF for forwarding to the (R)AN. [41]  
- S-NSSAI: mandatory; provided to the (R)AN as the HPLMN or VPLMN S-NSSAI, and may be updated if an Alternative S-NSSAI is received. [41]  
- User Plane Security Enforcement information: mandatory if Integrity Protection is "Preferred" or "Required"; includes UE Integrity Protection Maximum Data Rate if such indication is present. [41]

**Specifications.** Stage 2 TS 23.502 v18.14.0 (Rel-18) §4.3.2.2.1 and Stage 3 TS 29.281 v18.4.0 (Rel-18) §4.3.0 define the GTP-U protocol and its message types and usage. [43][42] Stage 3 TS 29.244 v18.10.0 (Rel-18) §5.20.1 and §7.4.4.1.3 define the GTP-U tunnel establishment for multi-access PDU sessions and QoS monitoring via GTP-U Path QoS Control Information. [40][44]

**Release and implementation notes.** The GTP-U tunnel setup supports dual connectivity in 5GC and IPv6 multihoming scenarios, where the same F-TEID may be assigned to multiple PDU sessions or UPFs, depending on configuration. The QoS monitoring feature is optional and depends on UPF capability, as indicated by the UP Function Features IE. [42][45] The exact handling of redundancy tunnels and DSCP values in QoS monitoring is implementation-specific and not fully defined in the sources. [44][45]

_Search terms (suggested by the model): GTP-U Setup Request; GTP-U Setup Response; GTP-U Path Setup; GTP-U Tunnel Establishment; GTP-U Message Transfer._

##### 2.2.2.2 QoS

**Purpose.** The QoS layer in the PDU Session Establishment Procedure ensures that user plane traffic is classified, marked, and forwarded according to quality of service requirements by establishing QoS Flows and configuring their parameters. It enables differentiation of traffic based on QoS profiles and rules, and facilitates mapping of traffic to Data Radio Bearers (DRBs) via QoS Flow identifiers (QFIs). [5][46][7]

**Network functions and interfaces.** The layer involves the SMF (which provides QoS profiles and rules to the UE and NG-RAN), the AMF (which forwards NAS messages with QoS information), and the gNB (which configures DRBs and applies QoS rules at the radio access level). The key interface is N2 (NGAP) between AMF and gNB, where QoS-related information is conveyed via NAS messages and RRC reconfiguration. [5][7][IM]

**Message flow.**  
1. SMF -> AMF: PDU Session Establishment Request (with QoS profile and QoS rules) [47]  
2. AMF -> gNB: PDU SESSION RESOURCE SETUP REQUEST (with NAS message including QoS-related information) [5]  
3. gNB -> UE: RRCReconfiguration (with DRB configuration and QFI-to-DRB mapping rules) [5]  
4. UE -> gNB: RRCReconfiguration Complete [5]  
5. gNB -> AMF: PDU SESSION RESOURCE SETUP RESPONSE [5]

**Mechanisms.** The QoS layer relies on QoS Flow identification via QFI, which is used to map user plane traffic to specific QoS flows and is carried in encapsulation headers on N3 and N9. A QFI is assigned to each QoS Flow and is unique within a PDU session, enabling consistent traffic treatment across the network. The QoS profile includes 5QI and ARP, and for GBR flows, includes GFBR, MFBR, and maximum packet loss rate; for Non-GBR flows, it includes Reflective QoS Attribute (RQA). These parameters are derived from PCC rules and provided to the UE via NAS messages. The layer also uses QoS rules, which contain a QFI, a Packet Filter Set, and a precedence value, to classify and mark uplink traffic. These rules are explicitly signalled by the SMF to the UE during PDU session establishment. The QoS Flow level QoS parameters (e.g. 5QI, GFBR) are signalled to the UE when dynamically assigned. [46][7][47]

**Key parameters and conditions.**  
- QFI (QoS Flow Identifier): mandatory; unique within a PDU session; may be dynamically assigned or equal to 5QI [46]  
- 5QI (5G QoS Identifier): mandatory; part of QoS profile; used to define QoS characteristics [7]  
- ARP (Allocation and Retention Priority): mandatory; part of QoS profile [7]  
- GFBR/MFBR (Guaranteed/Maximum Flow Bit Rate): mandatory only for GBR QoS flows; optional for Non-GBR [7]  
- Maximum Packet Loss Rate: mandatory only for GBR voice media flows [7]  
- RQA (Reflective QoS Attribute): optional; indicates traffic subject to reflective QoS at NAS level [7]  
- Packet Filter Set: optional; included in QoS rules only if explicitly signalled by SMF [48][47]  
- QoS rule precedence value: mandatory; set to the precedence value of the associated PCC rule [47]  
- QoS rule identifier: mandatory; unique within the PDU session [47]

**Specifications.** Stage 2: TS 23.501 [48], TS 38.300 [7]; Stage 3: TS 24.501 , TS 38.413  [46][7][47]

**Release and implementation notes.** QFI marking over Uu is optional, while QFI marking over NG-U is always present. The default QoS rule must be sent to the UE for every PDU session and is associated with a Non-GBR QoS Flow for IP or Ethernet type sessions. For unstructured type PDU sessions, the default QoS rule does not contain a Packet Filter Set and defines treatment for all packets. The sum of packet filters used by all signalled QoS rules must not exceed the number indicated by the UE. [5][48][7]

_Search terms (suggested by the model): PDU Session Establishment Request; PDU Session Establishment Response; QoS Flow Level Configuration; QoS Flow Identifier Assignment; QoS Parameters Configuration._

##### 2.2.2.3 Policy enforcement

**Purpose.** The policy enforcement layer ensures that service data flows are allowed or denied based on policy and charging rules, and enforces QoS and charging controls for each flow. It verifies that traffic is permitted through the gateway only if the corresponding PCC rule is active and charging authorization is valid. [49]

**Network functions and interfaces.** The PCEF (Policy and Charging Enforcement Function) interacts with the PCF (Policy and Charging Rules Function) via the Gx reference point. The PCF provides PCC rules to the PCEF, and the PCEF enforces these rules at the user plane. [50]

**Message flow.**  
1. PCF -> PCEF: PCC Rule (with service data flow template, QoS, and charging parameters) [50]  

**Mechanisms.** The PCEF enforces PCC rules by allowing service data flows to pass through the gateway only if the corresponding gate is open and an active PCC rule exists. For charging control, the PCEF ensures that traffic is only allowed if there is an active PCC rule and the OCS has authorized the applicable credit. If the PCEF detects traffic that violates a PCC rule, it discards the packet and does not report it for charging. [49] The PCEF also reports status changes to the PCF when service data flow conditions change, enabling real-time policy monitoring. [49]

**Key parameters and conditions.**  
- Service data flow template: mandatory; defines the packet detection criteria for a service data flow. [51]  
- PCC rule: mandatory; must be active for a service data flow to be allowed through the gateway. [49]  
- Charging key: conditional; required only if online charging is enabled. [49]  
- Traffic steering policy identifier: optional; used only if specified in a PCC rule. [50]

**Specifications.** Stage 2 TS 23.503 [52] defines the structure and function of PCC rules. Stage 3 TS 29.212 v18.2.0 (Rel-18) §4.4.1 and §4.4.2 specify the PCRF and PCEF roles, PCC rule provisioning via Gx, and enforcement of PCC rules at the PCEF. [53][50][49]

**Release and implementation notes.** The details associated with the Sp reference point are not specified in this release. The operator may configure an indicator in the UDM to prevent SM Policy Association establishment during PDU Session establishment, and this indicator is operator-specific and applies only within the HPLMN. [52] The procedure for provisioning predefined PCC rules is out of scope. [51] If IP flow mobility applies, the PCRF must provide authorized PCC/QoS rules to the BBERF based on routing rules from the PCEF. [50] The PCEF may support application detection and control, and if so, it must report detected application traffic start/stop events to the PCRF. [49]

_Check: 1 line(s) removed; unverified terms: Service Data Flow Status Change Event (not found in the sources)._

_Search terms (suggested by the model): Policy and Charging Rules Function (PCRF) interaction; PDU Session Establishment Request; PDU Session Establishment Accept; PDU Session Establishment Reject; Policy and Charging Control (PCC)._

### 2.3 5G core network service interfaces

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 29.500 v18.10.0; TS 29.501 v18.7.0; TS 29.504 v18.13.0; TS 29.510 v18.11.0; TS 29.520 v18.15.0; TS 29.522 v18.13.0. Search terms (suggested by the model): PDU Session Establishment Request; PDU Session Establishment Response; N6 Interface; PDU Session Resource Setup; PDU Session Establishment Accept. Note: the retrieved text does not describe this layer for the procedure.

## 3 Service layer procedure

### 3.1 Ims service layer procedures

**Applicable to this procedure.** The ims service layer procedures are relied upon in the PDU Session Establishment Procedure to ensure that a 5GS PDU session and a QoS flow for SIP signalling are available, with the UE setting the IM CN Subsystem Signalling Flag in the PDU SESSION ESTABLISHMENT REQUEST message to indicate SIP signalling, as specified in [1].

**Purpose.** The ims service layer procedures ensure that the UE establishes a 5GS PDU session with a QoS flow dedicated to SIP signalling and acquires a P-CSCF address for IMS service access, enabling IMS service continuity and emergency services support. The layer ensures the availability of a QoS flow for SIP signalling and facilitates P-CSCF discovery via the extended Protocol Configuration Options information element in the PDU SESSION ESTABLISHMENT REQUEST message. [1]

**Network functions and interfaces.** The UE interacts with the AMF (via N1 NAS), the SMF (via N11 Namf_Communication and N11 Nsmf_PDUSession), and the PCF (via N7 Npcf_SMPolicyControl) to establish a PDU session and configure QoS for SIP signalling. The P-CSCF address is discovered through the 5GS PDU session establishment procedure and is selected from either the ISIM or IMS management object. [1][54]

**Message flow.**  
1. UE -> SMF: PDU SESSION ESTABLISHMENT REQUEST (IM CN Subsystem Signalling Flag set in extended Protocol Configuration Options) [1]  
2. SMF -> UE: PDU SESSION ESTABLISHMENT ACCEPT (with list of P-CSCF IPv4 or IPv6 addresses in extended Protocol Configuration Options) [1]  
3. UE -> P-CSCF: SIP REGISTER (UserID-1 parameter with IMPI and optionally IMPU) [55]  

**Mechanisms.** The UE sets the IM CN Subsystem Signalling Flag in the extended Protocol Configuration Options to indicate SIP signalling use in the PDU session establishment request. This enables the network to allocate a QoS flow for SIP signalling and supports P-CSCF discovery. The UE selects a P-CSCF from either the ISIM or the IMS management object based on whether the UE is roaming and whether the IMS management object contains a P-CSCF list. The mechanism ensures that the UE can maintain IMS service continuity and emergency services access. [1]  

**Key parameters and conditions.**  
- IM CN Subsystem Signalling Flag: mandatory; set in the extended Protocol Configuration Options of the PDU SESSION ESTABLISHMENT REQUEST message. [1]  
- P-CSCF address list: mandatory; provided in the PDU SESSION ESTABLISHMENT ACCEPT message, ordered top-down with first entry having highest preference. [1]  
- Emergency services fallback: conditional; applies only if "ESFB is Y" and UE supports emergency services fallback as specified in 3GPP TS 23.501. [56][57]  

**Specifications.** Stage 3 TS 24.229 v18.11.0 (Rel-18) §U.2.2.1 and §U.2.2.6.5 for P-CSCF discovery and emergency services; Stage 3 TS 24.229 v18.11.0 (Rel-18) §W.2.2.1 for IP-CAN bearer and security association establishment; Stage 2 TS 23.228 v18.12.0 (Rel-18) §G.4.3 for NAT traversal and session establishment with IMS-ALG. [1][54][58][55]  

**Release and implementation notes.** The selection of a P-CSCF from the ISIM or IMS management object is implementation-dependent and may vary based on UE configuration and network policies. The handling of emergency services and fallback is conditional on UE capabilities and network support, and the UE may choose between emergency PDU session establishment and EPS bearer context activation based on implementation. [56][57]

_Search terms (suggested by the model): 3GPP TS 24.501; 3GPP TS 24.502; 3GPP TS 24.503; 3GPP TS 24.504; 3GPP TS 24.505._

### 3.2 Location procedures

**Not applicable, according to the indexed specifications.** The Location procedures layer is not involved in the PDU Session Establishment Procedure as the sources describe it only in the context of emergency sessions or regulatory services, and do not indicate any direct role in establishing a PDU session.

Searched: TS 23.167 v18.2.0; TS 23.271 v18.0.0; TS 23.273 v18.12.0; TS 36.455 v18.1.0; TS 37.355 v18.8.0; TS 38.455 v18.9.0.

## 4 Operations and management layer procedures

**Applicable to this procedure.** The operations and management layer procedures support the PDU Session Establishment Procedure by managing the setup and monitoring of PDU session resources, including the transmission of PDU Session Establishment Request and Response messages, and tracking success and failure cases via performance measurements [2].

**Purpose.** The operations and management layer of the PDU Session Establishment Procedure manages the establishment of PDU sessions by coordinating resource setup requests and responses between network functions, ensuring successful allocation of resources based on QoS requirements for NSSAI(s), and providing performance monitoring for setup success and failure. [59][60][61][62][2]

**Network functions and interfaces.** The entities involved are the AMF, SMF (or H-SMF), gNB, and N3IWF, interacting via the N11 Nsmf_PDUSession service (for SMF and H-SMF), the N2 NGAP interface (between AMF and gNB), and the N3IWF for non-3GPP access. [2][60][62][N2]

**Message flow.**  
1. AMF -> gNB: PDU SESSION RESOURCE SETUP REQUEST (with PDU Session Resource Setup Request IE) [59][61]  
2. gNB -> AMF: PDU SESSION RESOURCE SETUP RESPONSE (with PDU Session Resource Failed to Setup List IE or PDU Session Resource Setup Response List IE) [61][63]  
3. AMF -> N3IWF: PDU SESSION RESOURCE SETUP REQUEST (for non-3GPP access) [62]  
4. N3IWF -> AMF: PDU SESSION RESOURCE SETUP RESPONSE (with PDU Session Resource Failed to Setup List IE) [62]

**Mechanisms.** The procedure relies on the transmission of PDU SESSION RESOURCE SETUP REQUEST and RESPONSE messages between AMF and gNB via NGAP, and between AMF and N3IWF for non-3GPP access, to initiate and confirm PDU session resource setup. The success or failure of resource setup is signaled via the "PDU Session Resource Failed to Setup List" or "PDU Session Resource Setup Response List" IE, which enables performance monitoring and failure cause identification. [59][60][61][62][63]

**Key parameters and conditions.**  
- PDU Session Resource Failed to Setup List: conditional; included in PDU SESSION RESOURCE SETUP RESPONSE when setup fails, increments subcounter per failure cause [61]  
- PDU Session Resource Setup Response List: mandatory; included in PDU SESSION RESOURCE SETUP RESPONSE when setup succeeds, increments subcounter per S-NSSAI and PLMN ID [63]  
- Cause: mandatory; identifies failure cause in "PDU Session Resource Setup Unsuccessful Transfer" IE, encoded per clause 9.3.1.2 of TS 38.413  [61][62]  
- S-NSSAI and PLMN ID: conditional; used to split success counters per service and network [63]

**Specifications.** Stage 2 TS 23.502 defines the service interface and interaction between network functions; Stage 3 TS 38.413 defines the message structure and encoding of the "PDU Session Resource Failed to Setup List" and "PDU Session Resource Setup Response List" IEs. [61][62][63]

**Release and implementation notes.** The performance measurements are valid for packet switched traffic and apply to 5GS; the failure cause encoding is defined in clause 9.3.1.2 of TS 38.413 , and the measurement is split into subcounters per failure cause or per S-NSSAI/PLMN ID. [61][62][63]

_Search terms (suggested by the model): PDU Session Establishment Request; PDU Session Establishment Response; PDU Session Resource Setup; PDU Session Resource Setup Success; PDU Session Resource Setup Failure._

## 5 Charging procedures

**Applicable to this procedure.** The charging procedures layer, specifically through the Nchf_ConvergedCharging_Create and Nchf_ConvergedCharging_Notify operations, is used in the PDU Session Establishment Procedure to request initial charging resources and notify updates or termination of charging, as defined in [3] and [4].

**Purpose.** The charging procedures layer in the PDU Session Establishment Procedure enables the establishment and management of charging resources for a PDU session by facilitating communication between the Network Function (NF) that manages charging (CHF) and the NF that initiates the session (CTF). It supports the creation of charging resources, notification of charging state changes, and handling of offline charging scenarios. [3], [4]

**Network functions and interfaces.** The CHF (Charging Function) and CTF (Charging Function Termination Function) interact via the Nchf_ConvergedCharging service operations over HTTP/2 SBI. The CHF is responsible for managing charging resources and sending notifications, while the CTF (typically the SMF) initiates resource creation and receives charging updates. [4], [3]

**Message flow.**  
1. CTF (SMF) -> CHF: Nchf_ConvergedCharging_Create (Requested quota, notification URI) [3]  
2. CHF -> CTF: Nchf_ConvergedCharging_Notify (notification type, notifyUri) [4]  
3. Upon successful operation, CTF receives a "201 Created" response with Location header and allocated quota; on successful notification, receives "204 No Content" response. [4], [3]

**Mechanisms.** The layer relies on the Nchf_ConvergedCharging_Create service operation to initiate charging resource allocation when no existing charging data is present, and on the Nchf_ConvergedCharging_Notify service operation to notify the CTF of charging state changes such as re-authorization or termination. These mechanisms ensure that the CTF can dynamically manage charging resources and respond to updates from the CHF. [4], [3]

**Key parameters and conditions.**  
- Requested quota: mandatory; specifies the initial charging quota for the PDU session. [3]  
- Notification URI: mandatory; identifies the endpoint for charging notifications; included in both Create and Notify requests. [4], [3]  
- Location header: mandatory; returned in "201 Created" response; contains URI of the allocated charging resource. [3]  
- Notification type: mandatory; specifies whether the notification is for re-authorization or abort of charging. [4]  

**Specifications.** Stage 3 TS 32.291 v18.13.0 (Rel-18) §5.2.2.2 (Nchf_ConvergedCharging_Create), §5.2.2.5 (Nchf_ConvergedCharging_Notify); Stage 2 TS 23.503 v18.12.0 (Rel-18) §6.4 (Charging information attributes). [4], [3], [64]

**Release and implementation notes.** The "PDU Session with offline charging only" indication allows the SMF to use the Nchf_OfflineOnlyCharging service instead of Nchf_ConvergedCharging, and the PCF may set charging method to "offline" or "neither" for PCC rules in such sessions. This behavior is optional and depends on configuration or PCF provisioning. [64] The handling of reflective QoS timers and authorized AMBR values is aligned with UPF configuration, and the ATSSS feature is optional and not required for charging procedures. [40], [64]

_Search terms (suggested by the model): 3GPP TS 23.501; 3GPP TS 29.501; 3GPP TS 23.502; 3GPP TS 29.502; 3GPP TS 23.503._

## 6 Legal intercept procedures

**Not applicable, according to the indexed specifications.** no text in the mapped specifications relates this layer to the procedure (nearest distance 1.05)

Searched: TS 23.501 v18.12.0 §5.2.7.

## Sources

[1] TS 24.229 v18.11.0 (Rel-18) §U.2.2.1 Establishment of IP-CAN bearer and P-CSCF discovery  
[2] TS 28.552 v18.12.0 (Rel-18) §A.14 PDU session establishment related measurements  
[3] TS 32.291 v18.13.0 (Rel-18) §5.2.2.2 Nchf_ConvergedCharging_Create Operation, step 1,2a,2b  
[4] TS 32.291 v18.13.0 (Rel-18) §5.2.2.5 Nchf_ConvergedCharging_Notify Operation, step 1,2a,2b  
[5] TS 38.300 v18.11.0 (Rel-18) §A.1 PDU Session Establishment, step 1,2,3,4,5,6,7  
[6] TS 38.300 v18.11.0 (Rel-18) §16.3.4.4 PDU Session Setup Handling  
[7] TS 38.300 v18.11.0 (Rel-18) §12.1 Overview  
[8] TS 38.300 v18.11.0 (Rel-18) §16.12.5.1 RRC Connection Management, step 1,2,3,4,5,6  
[9] TS 38.300 v18.11.0 (Rel-18) §A.4 New QoS Flow with Explicit NAS Signalling, step 0,1,2,3,4,5,6,7  
[10] TS 38.331 v18.11.0 (Rel-18) – RRCReconfiguration  
[11] TS 38.331 v18.11.0 (Rel-18) – RRCSetupComplete  
[12] TS 38.331 v18.11.0 (Rel-18) – RRCSetupRequest  
[13] TS 38.413 v18.11.0 (Rel-18) §8.2.1.1 General  
[14] TS 38.413 v18.11.0 (Rel-18) §8.2.1.2 Successful Operation  
[15] TS 38.413 v18.11.0 (Rel-18) §8.2.1.2 Successful Operation, step 2,1  
[16] TS 38.423 v18.9.0 (Rel-18) §9.2.1.1 PDU Session Resources To Be Setup List  
[17] TS 37.483 v18.6.0 (Rel-18) §9.4.5 Information Element Definitions  
[18] TS 37.483 v18.6.0 (Rel-18) §8.3.1.2 Successful Operation  
[19] TS 38.401 v18.7.0 (Rel-18) §8.15.1.2 Multicast MBS Session Context Establishment, step 0,1,10,13,14,15,16,17  
[20] TS 33.501 v18.12.0 (Rel-18) §10.2.1.3 UE in RM-REGISTERED state requests a PDU Session for IMS Emergency services  
[21] TS 24.501 v18.14.0 (Rel-18) §5.4.2.2 NAS security mode control initiation by the network  
[22] TS 24.501 v18.14.0 (Rel-18) §5.4.1.2.4 EAP message reliable transport procedure  
[23] TS 24.501 v18.14.0 (Rel-18) §5.4.1.3.7 Abnormal cases  
[24] TS 24.301 v18.9.0 (Rel-18) §6.3.14 Handling of URSP provisioning  
[25] TS 24.501 v18.14.0 (Rel-18) §6.4.1.2 UE-requested PDU session establishment procedure initiation  
[26] TS 24.501 v18.14.0 (Rel-18) §6.4.1.4.1 General  
[27] TS 24.501 v18.14.0 (Rel-18) §6.4.1.3 UE-requested PDU session establishment procedure accepted by the network  
[28] TS 24.501 v18.14.0 (Rel-18) §6.4.1.6 Abnormal cases in the UE  
[29] TS 23.502 v18.14.0 (Rel-18) §4.16.4 SM Policy Association Establishment, step 4,5  
[30] TS 29.512 v18.13.0 (Rel-18) §4.2.6.1 General  
[31] TS 29.514 v18.13.0 (Rel-18) §4.2.5.22 Notification about PDU session established/terminated events  
[32] TS 29.513 v18.9.0 (Rel-18) §5.2.3.1 SM Policy Association Termination initiated by the SMF, step 1,2,3,4,4a,5,5a,6,6a  
[33] TS 29.513 v18.9.0 (Rel-18) §5.2.2.3 SM Policy Association Modification initiated by the SMF, step 7,7a,8,8a,9,10  
[34] TS 29.508 v18.11.0 (Rel-18) §4.1.1 Overview  
[35] TS 29.508 v18.11.0 (Rel-18) §4.2.3.1 General  
[36] TS 29.508 v18.11.0 (Rel-18) §A.2 Nsmf_EventExposure API  
[37] TS 29.508 v18.11.0 (Rel-18) §4.2.2.2 Notification about subscribed events, step 12,13  
[38] TS 29.508 v18.11.0 (Rel-18) §5.8 Feature negotiation  
[39] TS 29.508 v18.11.0 (Rel-18) §5.6.2.2 Type NsmfEventExposure  
[40] TS 29.244 v18.10.0 (Rel-18) §5.20.1 General  
[41] TS 23.502 v18.14.0 (Rel-18) §4.3.2.2.1 Non-roaming and Roaming with Local Breakout, step 11  
[42] TS 29.281 v18.4.0 (Rel-18) §4.3.0 General  
[43] TS 29.281 v18.4.0 (Rel-18) §6.1 General  
[44] TS 29.244 v18.10.0 (Rel-18) §7.4.4.1.3 GTP-U Path QoS Control Information IE within PFCP Association Setup Request  
[45] TS 29.244 v18.10.0 (Rel-18) §5.24.5.2 GTP-U path monitoring  
[46] TS 23.501 v18.12.0 (Rel-18) §5.7.1.1 QoS Flow  
[47] TS 23.501 v18.12.0 (Rel-18) §5.7.1.5 QoS Flow mapping  
[48] TS 23.501 v18.12.0 (Rel-18) §5.7.1.4 QoS Rules  
[49] TS 29.212 v18.2.0 (Rel-18) §4.4.2 PCEF  
[50] TS 29.212 v18.2.0 (Rel-18) §4.4.1 PCRF  
[51] TS 23.503 v18.12.0 (Rel-18) §6.3.1 General  
[52] TS 23.503 v18.12.0 (Rel-18) §6.2.2.1 General  
[53] TS 29.212 v18.2.0 (Rel-18) 4b.4.1 PCRF  
[54] TS 24.229 v18.11.0 (Rel-18) §W.2.2.1 Establishment of IP-CAN bearer and P-CSCF discovery  
[55] TS 23.167 v18.2.0 (Rel-18) §K.3 IMS Emergency Registration and Session Establishment, step 1,2,3,4,5,6,7a  
[56] TS 24.229 v18.11.0 (Rel-18) §U.2.2.6.5 Emergency services in dual registration mode  
[57] TS 24.229 v18.11.0 (Rel-18) §U.2.2.6.4 Emergency services in single-registration mode  
[58] TS 23.228 v18.12.0 (Rel-18) §G.4.3 Session establishment procedure  
[59] TS 28.552 v18.12.0 (Rel-18) §A.16 Monitoring of PDU session resource setup in NG-RAN  
[60] TS 28.552 v18.12.0 (Rel-18) §A.42 Monitoring of PDU session resource management for untrusted non-3GPP access  
[61] TS 28.552 v18.12.0 (Rel-18) §5.1.1.5.3 Number of PDU Sessions failed to setup  
[62] TS 28.552 v18.12.0 (Rel-18) §5.8.1.1.3 Number of PDU Sessions failed to setup  
[63] TS 28.552 v18.12.0 (Rel-18) §5.1.1.5.2 Number of PDU Sessions successfully setup  
[64] TS 23.503 v18.12.0 (Rel-18) §6.4 PDU Session related policy information  
[IM] Interface map (input/spec_structure.yaml)  

_Citation check: 5 citation(s) to non-existent sources were removed._

## Run statistics

**Total run time:** 9 min 37 s (577.1 s)  
**Total tokens:** 955,549 (939,552 input, 15,997 output)

| Stage | Calls | Input tokens | Output tokens | Time (s) |
|---|---:|---:|---:|---:|
| Embedding | 112 | 2,187 | 0 | 1.3 |
| LLM: search-term expansion | 21 | 3,295 | 696 | 32.2 |
| Reranking | 123 | 779,931 | 0 | 58.0 |
| LLM: relevance judge | 16 | 59,526 | 32 | 45.6 |
| LLM: section writer | 18 | 79,235 | 15,022 | 307.8 |
| LLM: applicability | 4 | 15,378 | 247 | 15.8 |
| **Total** | **294** | **939,552** | **15,997** | **460.6** |

_Input tokens: prompts sent to the LLM, texts embedded, query-passage pairs reranked. Output tokens: text generated by the LLM. Stage time is time spent in that model; the rest of the run time is loading models, searching the index and the checks._
