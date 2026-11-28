# IMS emergency call: structured explanation

**Release:** all indexed releases · **Model:** qwen3:4b-instruct-2507-q4_K_M · **Generated:** 2026-11-28 19:59

> Each section covers one layer of the 3GPP procedure layout. Statements cite the numbered sources at the end. This text is machine-generated: check it against the cited clauses before relying on it.

## Layout coverage

| Section | Layer | Applicability | Status |
|---|---|---|---|
| 1.1 | access stratum procedure (radio access procedure) > physical layer access setup and MAC setup procedures | Always | Explained |
| 1.2 | access stratum procedure (radio access procedure) > RAN layer 2 procedures | Always | Not found in the retrieved text |
| 1.3 | access stratum procedure (radio access procedure) > RRC procedures | Always | Explained |
| 1.4 | access stratum procedure (radio access procedure) > RAN to core interface procedure | Always | Explained |
| 1.5 | access stratum procedure (radio access procedure) > CU-DU Split NGRAN Procedures | Always | Not found in the retrieved text |
| 2.1.1 | non access stratum procedure > mobility management procedure > access and authentication | Always | Explained |
| 2.1.2 | non access stratum procedure > mobility management procedure > registration | Always | Explained |
| 2.1.3 | non access stratum procedure > mobility management procedure > mobility | Always | Explained |
| 2.1.4 | non access stratum procedure > mobility management procedure > event exposure | Always | Not found in the retrieved text |
| 2.2.1.1 | non access stratum procedure > session management procedures > control path > session setup | Always | Explained |
| 2.2.1.2 | non access stratum procedure > session management procedures > control path > session policy | Always | Explained |
| 2.2.1.3 | non access stratum procedure > session management procedures > control path > event exposure | Always | Not found in the retrieved text |
| 2.2.2.1 | non access stratum procedure > session management procedures > data path > GTPU tunnel setup | Always | Not found in the retrieved text |
| 2.2.2.2 | non access stratum procedure > session management procedures > data path > QoS | Always | Explained |
| 2.2.2.3 | non access stratum procedure > session management procedures > data path > policy enforcement | Always | Explained |
| 2.3 | non access stratum procedure > 5G core network service interfaces | Always | Not found in the retrieved text |
| 3.1 | service layer procedure > ims service layer procedures | **Applicable** | Explained |
| 3.2 | service layer procedure > Location procedures | **Applicable** | Explained |
| 4 | operations and management layer procedures | **Not applicable** | Not applicable |
| 5 | charging procedures | **Not applicable** | Not applicable |
| 6 | legal intercept procedures | **Not applicable** | Not applicable |

_Applicability: "Always" layers take part in every system procedure; the others are selectively applicable and are decided per procedure from the retrieved specifications._

_"Not applicable" means the indexed specifications do not show the layer taking part. A layer defined mainly in specifications that are not indexed (for example charging in TS 32.255, lawful interception in TS 33.127 and TS 33.128) can be reported as not applicable although it applies. Index those specifications and map them to the layer to decide it properly._

## Selectively applicable layers

- **3.1 Ims service layer procedures:** **Applicable to this procedure.** The service layer procedure handles emergency session establishment by enabling the UE to perform initial emergency registration with an "sos" SIP URI parameter and managing independent handling of emergency call signalling and media, as specified in [1].
- **3.2 Location procedures:** **Applicable to this procedure.** The IMS emergency location procedure, as described in [2], enables the ECS to determine the appropriate PSAP/EC and allocate an ESQK for routing the emergency call, forming part of the session establishment process.
- **4 Operations and management layer procedures:** **Not applicable, according to the indexed specifications.** The sources do not describe any role for the operations and management layer procedures in the IMS emergency call procedure, as none of the listed sources relate to emergency call handling or IMS-specific emergency services.
- **5 Charging procedures:** **Not applicable, according to the indexed specifications.** The sources describe converged charging procedures for session and event-based services, including quota management and notifications, but do not mention any involvement of charging procedures in IMS emergency calls.
- **6 Legal intercept procedures:** **Not applicable, according to the indexed specifications.** no text in the mapped specifications relates this layer to the procedure (nearest distance 1.07)

## 1 Access stratum procedure (radio access procedure)

### 1.1 Physical layer access setup and MAC setup procedures

**Purpose.** This layer initializes the Random Access procedure by selecting random access resources and configuring parameters based on RRC settings and cell-specific conditions, enabling the UE to initiate access to the network. [3][4][3][3]

**Network functions and interfaces.** The MAC entity and RRC sublayer interact to initiate the Random Access procedure; the procedure is triggered by a PDCCH order or RRC configuration. [4][3]

**Message flow.**  
1. MAC entity -> UE: Random Access procedure initialization (with ra-PreambleIndex, ra-PRACH-MaskIndex, and RA_TYPE) [4][3]  
3. MAC entity -> UE: Contention Resolution (via PDCCH order) [3]

**Mechanisms.** The layer relies on random access resource selection using prach-ConfigurationIndex and ra-PreambleIndex; it uses power ramping via powerRampingStepHighPriority and scalingFactorBI to prioritize access; it applies backoff indicators to manage contention; it uses RA_TYPE (2-step or 4-step) to determine the access procedure flow. [3][4][3][3]

**Key parameters and conditions.**  
- ra-PreambleIndex: conditional; required if initiated by PDCCH order for SCell or LTM candidate cell, and not 0b000000. [4][3]  
- ra-PRACH-MaskIndex: conditional; required for SCell access. [4]  
- RA_TYPE: set to 2-stepRA if 2-step RA resources are available and RSRP is above msgA-RSRP-Threshold; otherwise set to 4-stepRA. [3]  
- powerRampingStepHighPriority: mandatory if configured in ra-PrioritizationForAccessIdentity or ra-PrioritizationForSlicing; used to set PREAMBLE_POWER_RAMPING_STEP. [5]  
- scalingFactorBI: mandatory if configured in ra-PrioritizationForAccessIdentity; used to scale power ramping. [5]  
- PREAMBLE_TRANSMISSION_COUNTER: initialized to 1; incremented during preamble transmission. [4]  
- PREAMBLE_BACKOFF: set to 0 ms initially; used to manage contention. [4]  
- PCMAX: set to PCMAX,f,c of selected carrier (SUL or NUL). [3][3]  
- ra-ResponseWindowSize: used to define the window for monitoring RA response (SpCell only). [4][3]  
- mac-ContentionResolutionTimer: used for contention resolution (SpCell only). [4][3]  

**Specifications.** Stage 2: TS 36.321 §5.1.1; Stage 3: TS 38.321 §5.1.1, §5.1.1a. [3][4][3][3]

**Release and implementation notes.** The behavior of enhanced coverage level selection depends on RSRP thresholds configured in rsrp-ThresholdsPrachInfoList; if no thresholds are configured, the UE defaults to enhanced coverage level 0. [4] For NB-IoT UEs, RSRP is measured on the anchor carrier. [4] The selection of RA_TYPE and power ramping parameters may be influenced by access identity and slicing configurations, with UE implementation determining values if multiple configurations exist. [5]

_Check: 1 line(s) removed; unverified terms: Transmission of Random Access Preamble (not found in the sources)._

_Search terms (curated): random access procedure initialization; ra-Prioritization powerRampingStepHighPriority scalingFactorBI for access identity; prioritized random access parameters; backoff indicator; contention based random access Msg3 with RRCSetupRequest._

### 1.2 RAN layer 2 procedures

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 36.300 v18.8.0; TS 38.300 v18.11.0; TS 36.314 v18.0.0; TS 36.322 v18.0.0; TS 36.323 v18.0.0; TS 37.324 v18.0.0; TS 38.314 v18.0.0; TS 38.322 v18.2.0; TS 38.323 v18.5.0. Note: the retrieved text does not describe this layer for the procedure.

### 1.3 RRC procedures

**Purpose.** The RRC procedures in the IMS emergency call procedure establish and manage an RRC connection to enable emergency service bearer setup, including transmission of initial NAS dedicated information from the UE to the network. This is achieved through RRC connection establishment, which includes SRB1 setup and the transmission of the RRCSetupRequest message with specific parameters indicating the cause of connection establishment and UE identity. [6]

**Network functions and interfaces.** The RRC procedures are implemented between the UE and the AMF via the N1 interface (NAS), where the AMF acts as the producer and the UE as the consumer. The RRC layer operates within the access stratum and is part of the NAS signaling flow managed by the N1 interface. [n]

**Message flow.**  
1. UE -> AMF: RRCSetupRequest (establishmentCause, ue-Identity) [7]  
2. AMF -> UE: RRCSetup (with RRCSetupComplete response if successful) [6]  
3. UE -> AMF: RRCSetupComplete (upon successful RRC connection establishment) [6]  

**Mechanisms.** The RRC connection establishment mechanism enables the UE to initiate a connection with the network to support emergency services, with the establishmentCause set to "emergency" when an IMS emergency call is initiated. The mechanism includes the use of the RRCSetupRequest message to carry the UE identity and the establishment cause, which is derived from upper-layer indications or emergency call triggers. The barring exemption for emergency calls allows (e)RedCap and 2Rx XR UEs to access barred cells for emergency calls, as defined by the barringExemptEmergencyCall parameter in SIB1. [8] The IMS emergency support indication (ims-EmergencySupport) in SIB1 informs the UE whether emergency bearer services are supported in a cell, which is critical for determining eligibility to initiate an emergency call. [9] The RRCReject message, including the waitTime parameter, is used when the network rejects the RRC connection establishment, allowing the UE to retry after a specified delay. [6]

**Key parameters and conditions.**  
- establishmentCause: conditional; set to "emergency" when an IMS emergency call is initiated, or to "mps-PriorityAccess" if triggered by a priority access indication; derived from upper-layer input or emergency service trigger. [7]  
- ue-Identity: mandatory; set to ng-5G-S-TMSI-Part1 if upper layers provide a 5G-S-TMSI, otherwise a 39-bit random value is drawn and used. [7]  
- waitTime: mandatory; included in RRCReject message, specifies the delay in seconds before retrying RRC connection establishment. [6]  
- ims-EmergencySupport: conditional; provided in SIB1 to indicate whether emergency bearer services are supported in a cell, used to determine if emergency call can be initiated. [9]  

**Specifications.** Stage 2 TS 38.300 v18.11.0 (Rel-18) §16.5.5 (barring exemption for emergency calls), §16.6.1 (SNPN emergency support), and Stage 3 TS 38.331 v18.11.0 (Rel-18) §5.3.3.1 (RRC connection establishment), §5.3.3.3 (RRCSetupRequest message content), and §5.3.3.3 (RRCReject message). [8][9][6][7]  

**Release and implementation notes.** The barring exemption for emergency calls is enabled via the barringExemptEmergencyCall parameter in SIB1, which applies to (e)RedCap and 2Rx XR UEs. The RRC connection establishment procedure supports emergency calls only if the network supports IMS emergency bearer services, as indicated by the ims-EmergencySupport field in SIB1. For UEs in limited service mode, emergency bearer support is indicated via the imsEmergencySupportForSNPN field in SIB1. The security procedures for emergency calls use 'NULL' algorithms for ciphering and integrity protection when the UE is not authenticated, and these are applied during handover as specified in TS 38.331 [10]. The exact behavior of cell re-selection and TA reporting is implementation-dependent and not fully specified in the sources. [7][10]

_Search terms (curated): unified access control access category 2 emergency; barring exemption for emergency calls; access barring check uac-BarringInfo; RRCSetupRequest establishmentCause emergency; RRC connection establishment; RRCReject waitTime; IMS emergency support indication ims-EmergencySupport in SIB1; limited service state camping on acceptable cell._

### 1.4 RAN to core interface procedure

**Purpose.** The RAN to core interface procedure in IMS emergency call establishes and manages the initial UE context and PDU session resources with priority handling to ensure emergency service delivery, including pre-emption of lower priority resources when necessary. It ensures that emergency QoS flows are allocated with appropriate priority and resource allocation mechanisms. [11][12][13]

**Network functions and interfaces.** The NG-RAN node (RAN) interacts with the AMF (Access and Mobility Management Function) via the N1 interface (N1 NAS) to establish and manage UE context and PDU session resources for emergency services. [12][14]

**Message flow.**  
1. AMF -> NG-RAN node: PDU SESSION RESOURCE SETUP REQUEST message (PDU Session Resource Setup Request List IE, RAN Paging Priority IE, Redundant PDU Session Information IE, Network Instance IE, Additional UL NG-U UP TNL Information IE, PDU Session Type IE, Global RAN Node ID of Secondary NG-RAN Node IE, PDU Session Pair ID IE) [12][13]  
2. NG-RAN node -> AMF: PDU SESSION RESOURCE SETUP RESPONSE message (PDU Session Resource Setup Response Transfer IE with QoS Flow per TNL Information IE, mapped E-RAB ID, UL NG-U UP TNL Information IE, Additional DL QoS Flow per TNL Information IE) [12][13]  
3. NG-RAN node -> UE: Initial Context Setup (via RRC message) with RRC Establishment Cause set to emergency [14]

**Mechanisms.** The RAN admission control uses the RRC establishment cause to identify emergency calls, triggering priority-based resource allocation. The Allocation and Retention Priority IE and Pre-emption indicators (Pre-emption Capability IE and Pre-emption Vulnerability IE) are used to determine whether resource pre-emption is triggered and which E-RABs are subject to pre-emption, ensuring that emergency resources are allocated unconditionally and immediately. The pre-emption process only affects E-RABs with lower priority, in ascending order of priority, to maintain service continuity for higher-priority users. The PDU session resource setup ensures that emergency QoS flows are established with dedicated DRBs and associated transport bearers, and the NG-RAN node stores the mapping between E-RABs and PDU sessions for QoS flow management. The Emergency Fallback Indicator enables the RAN to signal emergency service fallback to the core network. [11][12][15][13]

**Key parameters and conditions.**  
- RRC Establishment Cause: mandatory; set to "emergency" to trigger emergency-specific resource handling. [14]  
- Allocation and Retention Priority IE: mandatory; used to determine resource allocation and pre-emption behavior. [11]  
- Pre-emption Capability IE: conditional; if set to "may trigger pre-emption", pre-emption may be triggered; if set to "shall not trigger pre-emption", no pre-emption is triggered. [11]  
- Pre-emption Vulnerability IE: conditional; if set to "pre-emptable", the E-RAB is included in pre-emption; if set to "not pre-emptable", it is excluded. [11]  
- Priority Level IE: conditional; if set to "no priority", pre-emption indicators are overridden with "shall not trigger pre-emption" and "not pre-emptable". [11]  
- PDU Session Resource Setup Request List IE: mandatory; contains at least one PDU session resource to be set up. [12]  
- RAN Paging Priority IE: optional; used to determine paging priority for UE in RRC_INACTIVE state. [12]  
- Redundant PDU Session Information IE: conditional; if included, redundant user plane is set up and paired PDU sessions are identified. [13]  
- Network Instance IE: conditional; if included and Common Network Instance IE is not present, used to select transport network resources. [12]  
- Additional UL NG-U UP TNL Information IE: optional; if included, additional transport bearers may be allocated for split PDU sessions. [12]  

**Specifications.**  
- Stage 2: TS 23.502 [23.502] (N1 NAS service)  
- Stage 3: TS 38.413 v18.11.0 (Rel-18) §8.2.1.2 (PDU session resource setup successful operation), §8.3.1.1 (Initial Context Setup), §9.3.1.26 (Emergency Fallback Indicator), §8.6.2.1 (Initial UE Message) [11][12][15][13][14]  

**Release and implementation notes.** The pre-emption behavior and resource allocation rules are operator-dependent, though the pre-emption indicators are defined with fixed values. The handling of redundant PDU sessions and split transport bearers is conditional on support and configuration. The use of the Emergency Fallback Indicator is defined only in the context of signaling, not in terms of actual fallback behavior. [11][13]

_Search terms (curated): RAN admission control based on RRC establishment cause emergency; pre-emption of lower priority resources allocation and retention priority; Initial UE Message with RRC Establishment Cause; Initial Context Setup for emergency; Emergency Fallback Indicator; PDU Session Resource Setup for emergency QoS flow._

### 1.5 CU-DU Split NGRAN Procedures

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 36.300 v18.8.0; TS 38.300 v18.11.0; TS 37.482 v18.1.0; TS 37.483 v18.6.0; TS 38.401 v18.7.0; TS 38.472 v18.1.0; TS 38.473 v18.11.0; TS 38.474 v18.0.0. Note: the retrieved text does not describe this layer for the procedure.

## 2 Non access stratum procedure

### 2.1 Mobility management procedure

#### 2.1.1 Access and authentication

**Purpose.** This layer enables the establishment of an IMS emergency session without requiring full authentication or security protection, allowing unauthenticated UEs to access emergency services under specific network policies. It ensures that emergency bearer setup can proceed even if authentication fails or the UE lacks a valid subscription, using null integrity and ciphering algorithms when necessary. [16]

**Network functions and interfaces.** The AMF and UE interact via the N1 NAS interface for NAS messages and security mode control. The AMF may also communicate with the SMF via the N11 Namf_Communication interface to indicate emergency bearer setup. [16][17]

**Message flow.**  
1. UE -> AMF: Emergency Registration request (indicating intent to establish emergency services) [17]  
2. AMF -> UE: NAS Security Mode Command selecting NULL integrity (NIA0) and NULL ciphering (NEA0) algorithms [16][18][17]  
3. UE -> AMF: Authentication Failure message (if authentication fails in UE or AMF) [16][19]  
4. AMF -> UE: NAS Security Mode Command selecting NULL integrity (NIA0) and NULL ciphering (NEA0) algorithms (if authentication fails and policy allows unauthenticated emergency sessions) [16][17]  

**Mechanisms.** The procedure relies on emergency registration without authentication, where the UE initiates registration to request emergency services without requiring network authentication. The network uses the PEI (Physical Entity Identifier) as the UE identifier when no SUPI is available or authentication fails. Null integrity and ciphering algorithms (NIA0 and NEA0) are applied to protect NAS messages during emergency bearer setup, even if authentication fails. The AMF continues using the current 5G security context after authentication failure, and does not send an Authentication Reject message if the serving network policy allows unauthenticated emergency sessions. This mechanism ensures emergency services can be delivered without requiring full authentication or security setup. [16][18][17][19]

**Key parameters and conditions.**  
- NIA0 (NULL integrity): mandatory when authentication fails and policy allows unauthenticated emergency sessions; used regardless of previously announced algorithms [16][18][17]  
- NEA0 (NULL ciphering): mandatory when authentication fails and policy allows unauthenticated emergency sessions; used regardless of previously announced algorithms [16][18][17]  
- PEI: used as UE identifier when SUPI is not available or authentication fails [18]  
- Serving network policy: determines whether unauthenticated emergency sessions are allowed; if allowed, emergency bearer setup proceeds with null algorithms and current security context [16][17]  

**Specifications.** Stage 2 TS 33.501 v18.12.0 (Rel-18) §10.2.1.3, §10.2.2.1, §10.2.2.2; Stage 2 TS 33.401 v18.3.0 (Rel-18) §15.2.1.2, §15.2.2.1; Stage 3 TS 24.501  clauses 5.4.1.2.4.5 and 5.4.1.3.7 [16][19]  

**Release and implementation notes.** The behavior of authentication failure handling and use of null algorithms is defined for all releases, and the rules for marking stored security contexts as invalid and preventing updates to USIM/non-volatile memory apply in all indexed releases. The handling of NAS COUNT wrap-around is permitted when null algorithms are used, and the initialization of NAS COUNT values is not critical. [16][18][17][19]

_Check: 1 line(s) removed; unverified terms: Indication that emergency bearer setup is unauthenticated (not found in the sources)._

_Search terms (curated): emergency registration without authentication; unauthenticated UE with PEI as identifier; null integrity and ciphering algorithms for emergency; authentication failure allowed to proceed for emergency services; emergency services without USIM._

#### 2.1.2 Registration

**Purpose.** This layer enables a UE to initiate emergency registration when emergency services are required, ensuring the network acknowledges the UE's emergency service capability and provides emergency-related information such as emergency number lists. It supports emergency registration for UEs that may lack normal service access, including those with no SUPI or in limited service states. [20]

**Network functions and interfaces.** The AMF (Access and Mobility Management Function) acts as the producer and primary network function, interacting with the UE via the N1 NAS interface. The AMF may also interact with the UDM (Unified Data Management) via the N8 interface for subscriber data handling, though no explicit data retrieval is required during emergency registration. [IM]

**Message flow.**  
1. UE -> AMF: REGISTRATION REQUEST (5GS registration type IE set to "emergency registration") [20]  
2. AMF -> UE: REGISTRATION ACCEPT (with emergency services support indicator, may include Emergency number list IE) [20]  
3. UE -> AMF: REGISTRATION REQUEST (with 5GS registration type IE set to "emergency registration") [21]  
4. AMF -> UE: REGISTRATION REJECT (with 5GMM cause #5 "PEI not accepted") [21]  
5. UE -> AMF: REGISTRATION REQUEST (with 5GS registration type IE set to "emergency registration") [22]  
6. AMF -> UE: REGISTRATION REJECT (with 5GMM cause not #5) [21]  
7. UE -> AMF: PLMN or SNPN selection (if in shared network and initial registration failed) [21]  
8. AMF -> UE: REGISTRATION REQUEST (with emergency registration type and selected PLMN/SNPN) [21]  

**Mechanisms.** The procedure relies on the 5GS registration type IE being set to "emergency registration" in the REGISTRATION REQUEST message to indicate emergency service intent [20]. The AMF may skip authentication and security setup if configured to support emergency registration for unauthenticated UEs, ensuring faster emergency service access [23]. The AMF does not update the UDM or check access, regional, or subscription restrictions during emergency registration, reducing processing overhead [23]. The network may send a Local Emergency Numbers List or Extended Local Emergency Numbers List in the REGISTRATION ACCEPT message, which the UE stores and provides to upper layers for emergency call routing [24]. The emergency number list validity is restricted by country or PLMN, ensuring compliance with national emergency call regulations [24].

**Key parameters and conditions.**  
- 5GS registration type IE: mandatory; must be set to "emergency registration" in the REGISTRATION REQUEST message [20]  
- Emergency number list IE: conditional; included in REGISTRATION ACCEPT if network supports it [24]  
- PEI: mandatory if UE has no SUPI or valid 5G-GUTI; included in NAS message instead of encrypted SUCI [23]  
- NSSAI: not included by UE; AMF does not send Allowed NSSAI [23]  
- Authentication: skipped or accepted with failure; NAS messages not protected by security functions if authentication is skipped or fails [23]  

**Specifications.** Stage 3 TS 24.501 v18.14.0 (Rel-18) §5.5.1.2.1, §5.5.1.2.6, §5.5.1.2.6A, §5.5.1.2.7, and §5.3.7; Stage 2 TS 23.502 v18.14.0 (Rel-18) §4.12.2.3 [23]  

**Release and implementation notes.** The procedure allows for emergency registration even when authentication is skipped or fails, and the AMF must still derive and provide an N3IWF key for IKE SA establishment regardless of authentication outcome [23]. In shared networks, the UE may attempt PLMN or SNPN selection after a registration rejection to retry emergency registration [21]. The emergency number list validity and storage rules are implementation-specific and must comply with national emergency call regulations [24]. The upper layers may request implementation-specific mechanisms (e.g., procedures in TS 24.229) to route emergency calls to alternative IP-CANs if registration fails [21].

_Search terms (curated): 5GS registration type emergency registration; emergency registered UE; emergency services support indicator in Registration Accept; emergency number list; Initial registration for emergency services not accepted._

#### 2.1.3 Mobility

**Purpose.** This layer enables the UE to request emergency services when the 5GC does not support them, by triggering a fallback to either E-UTRA connected to 5GC or to E-UTRAN connected to EPC. It ensures continuity of emergency session by coordinating RAT or system fallback through mobility procedures. [25]

**Network functions and interfaces.** The AMF and NG-RAN are involved; the AMF initiates the N2 procedure to trigger mobility (handover or redirection) to a target RAN node. [25]

**Message flow.**  
1. UE -> AMF: Service Request (Service Type = Emergency Services fallback) [25]  

**Mechanisms.** Emergency Services Fallback is triggered when the AMF indicates support in the Registration Accept message, and the UE sends a Service Request with Emergency Services fallback. The AMF uses the N2 procedure to instruct NG-RAN on the target CN, enabling inter-RAT or inter-system fallback. The target CN is conveyed to the UE to allow appropriate NAS procedures (S1 or N1 Mode). [25]  
The fallback results in either connected state mobility (handover) or idle state mobility (redirection) based on network configuration and radio conditions. [26]  
If the UE has an emergency PDU session, the AMF sends emergency indication and equipment identifier to MSC Server via MME_SRVCC to initiate SRVCC for emergency session continuity. [27]  

**Key parameters and conditions.**  
- Service Type: mandatory; set to Emergency Services fallback in Service Request [25]  
- Target CN: conditional; indicated in N2 Request based on support for emergency services in 5GC or EPC [25]  
- Follow-on request and active flag: conditional; included in Registration or Tracking Area Update request if UE has pending user data [25]  

**Specifications.** Stage 2 TS 23.501 §5.16.4.11, TS 23.502 §4.13.5.7, TS 38.300 §16.5.4, TS 23.216 §4.2.7.2 and §6.5.5 [25][26][27][28]  

**Release and implementation notes.** Emergency Services Fallback is supported only for PLMN and not for SNPN. If the UE has signalled S1 mode disabled for a network supporting only IMS voice via EPS fallback, AMF will not indicate emergency services fallback over 3GPP access. [25]  
The 5G-SRVCC procedure may fail if the UE has a non-emergency voice session and an emergency PDU session without voice. [27]  
The emergency PDU session is established with "5G-SRVCC operation possible" indication in N2 Request if needed, and restored to prior status upon release. [28]

_Check: 3 line(s) removed; unverified terms: N2 Request indicating emergency services fallback and target CN, Handover or redirection to E-UTRA connected to 5GC or E-UTRAN connected to EPS, Registration or Tracking Area Update request with Follow-on request and active flag (not found in the sources)._

_Search terms (curated): emergency services fallback to EPS or E-UTRA; service request for emergency services fallback; location continuity for handover of an emergency session; 5G-SRVCC for IMS emergency sessions; emergency PDU session handling for SRVCC._

#### 2.1.4 Event exposure

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0; TS 29.517 v18.11.0. Note: the retrieved text does not describe this layer for the procedure.

### 2.2 Session management procedures

#### 2.2.1 Control path

##### 2.2.1.1 Session setup

**Purpose.** This layer establishes a PDU session for emergency services in the IMS emergency call procedure, ensuring dedicated, secure, and prioritized network resources are allocated exclusively for emergency traffic. It guarantees that emergency sessions are handled independently from non-emergency sessions and that no other traffic is allowed on the session. [29]

**Network functions and interfaces.** The UE initiates the procedure via the N1 NAS interface to the AMF, which then forwards the request to the SMF via the N11 Namf_Communication interface. The SMF performs session setup and interacts with the UPF via the N4 PFCP interface. [IM]

**Message flow.**  
1. UE -> AMF: NAS Message (PDU Session Establishment Request, Request Type = "Emergency Request", UE Requested DNN, PDU Session ID, [Alternative S-NSSAI], [Port Management Information Container]) [29]  
2. AMF -> SMF: N11 Namf_Communication (PDU Session Establishment Request) [IM]  
3. SMF -> UPF: PFCP message (PDU Session Establishment Request) [IM]  
4. UPF -> SMF: PFCP message (PDU Session Establishment Accept) [IM]  
5. SMF -> UE: NAS Message (PDU Session Establishment Accept) [29]

**Mechanisms.** The procedure relies on the emergency DNN to define the session scope, ensuring that only emergency-related traffic is allowed. The SMF selects the UPF and SMF based on emergency configuration data, guaranteeing that the session is established within the Serving PLMN or SNPN, ensuring consistent IP address allocation. The UPF blocks all traffic not directed to network functions (e.g., P-CSCF) providing emergency services, ensuring isolation of emergency traffic. The emergency PDU session is dedicated and cannot be shared or converted to a non-emergency context, preserving the emergency nature of the session. [30][31]

**Key parameters and conditions.**  
- Request Type: mandatory; must be set to "Emergency Request" when establishing a new emergency PDU session; conditional on whether an existing emergency session exists. [29]  
- Emergency DNN: mandatory; used to identify the DNN for emergency services; must be used in SMF and UPF selection. [30]  
- PDU Session ID: mandatory; must be unique across all PDU sessions over any access type; UE allocates it and ensures it is not reused for non-emergency sessions. [29]  
- Authorized QoS rules: mandatory; set according to emergency QoS parameters as specified in clause 5.16.4 of TS 23.501; must not allow non-emergency traffic. [32]  
- Packet filters: conditional; number must not exceed UE capability; valid for the lifetime of the session. [29]

**Specifications.** Stage 2: TS 23.501 v18.12.0 (Rel-18) §5.16.4.5, §5.16.4.9; Stage 3: TS 24.501 v18.14.0 (Rel-18) §6.4.1.2, §6.4.1.3, §6.4.1.7. [30][31][29][33][32]

**Release and implementation notes.** The handling of duplicate emergency PDU sessions is defined in clause 4.3.4.2 of TS 23.502, and if the UE releases an emergency session locally before the SMF has released it due to inactivity, the SMF removes the old session as part of establishing the new one. The use of header compression is optional and only applies if previously negotiated. The PDU session type for emergency services is set to the IP version capability as specified in clause 6.2.4.2. [29][33]

_Search terms (curated): PDU session establishment request type emergency request; emergency DNN; SMF and UPF selection for emergency services; emergency PDU session handling; P-CSCF address for emergency._

##### 2.2.1.2 Session policy

**Purpose.** The session policy layer ensures that PDU sessions established for IMS emergency services are strictly restricted to emergency traffic, IMS signalling, and user location retrieval, and that QoS parameters prioritize emergency sessions using reserved ARP values. It enforces operator-defined policies for authorization and traffic restriction without requiring subscription checks. [34]

**Network functions and interfaces.** The PCF and SMF interact via the N7 reference point using the Npcf_SMPolicyControl service, exchanging PCC Rules and session policy information over HTTP/2 SBI. [IM]

**Message flow.**  
1. SMF -> PCF: HTTP POST (PCC Rule Request) (dnn, supi, pei, invalidSupi, gpsi) [35]  
2. PCF -> SMF: HTTP POST (PCC Rule Response) (authDefQos, priorityLevel, preemptCap, preemptVuln, accessType, sessionAMBR) [35]  

**Mechanisms.** The PCF determines if a PDU session is for an emergency service by checking whether the "dnn" attribute in the request matches an Emergency DNN from a configurable list. It then provisions PCC Rules that restrict access to emergency services (e.g., P-CSCF, DNS, DHCP, SUPL) as per local operator policies. The PCF assigns a reserved ARP value in the "priorityLevel" attribute to prioritize emergency sessions, ensuring QoS prioritization during admission control. If the "accessType" is "3GPP_ACCESS", it sets "preemptCap" and "preemptVuln" attributes according to local policies. The PCF may also provision a Session-AMBR, and if PCC Rules fail to be provisioned, error handling is triggered. [35]  

**Key parameters and conditions.**  
- dnn: mandatory; must match an Emergency DNN in the configurable list to trigger emergency session handling. [35]  
- supi: optional; may be included if available; if not available or unauthenticated, the SMF includes pei and sets invalidSupi to "true". [35]  
- pei: optional; included if SUPI is unavailable or unauthenticated. [35]  
- invalidSupi: optional; set to "true" when SUPI is unavailable or unauthenticated. [35]  
- gpsi: optional; included if available. [35]  
- priorityLevel: conditional; assigned only if an IMS emergency session is prioritized, and must be a reserved value for intra-operator use of IMS emergency services. [34]  
- accessType: conditional; if set to "3GPP_ACCESS", the "preemptCap" and "preemptVuln" attributes are assigned according to local policies. [35]  

**Specifications.** Stage 2: TS 23.503 v18.12.0 §6.1.3.10; Stage 3: TS 29.512 v18.13.0 §4.2.2.9. [34][35]  

**Release and implementation notes.** For IMS emergency services prior to Rel-18, static policy functions were allowed for voice/GTT services only, and dynamic PCC was not required. Emergency services are not supported for SNPN when UE accesses via NWu over a PLMN. The PCF does not perform subscription checks and relies solely on locally configured operator policies. [36][35]

_Search terms (curated): PCC for emergency services; IMS emergency session support in PCF; emergency indicator in Npcf_PolicyAuthorization._

##### 2.2.1.3 Event exposure

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 29.508 v18.11.0; TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0. Search terms (suggested by the model): Event Exposure for Emergency Call Initiation; Emergency Call Registration; Emergency Call Session Establishment; Emergency Call State Management; Emergency Call Event Notification. Note: the retrieved text does not describe this layer for the procedure.

#### 2.2.2 Data path

##### 2.2.2.1 GTPU tunnel setup

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.214 v18.0.0; TS 23.501 v18.12.0 §5.8; TS 23.502 v18.14.0 §4.3.2; TS 23.502 v18.14.0 §4.4.1; TS 29.244 v18.10.0; TS 29.274 v18.8.0; TS 29.281 v18.4.0; TS 36.413 v18.4.0; TS 36.414 v18.0.0; TS 36.424 v18.0.0; TS 36.425 v18.0.0; TS 38.414 v18.0.0; TS 38.415 v18.2.0; TS 38.424 v18.0.0; TS 38.425 v18.1.0; TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0. Search terms (suggested by the model): GTP-U tunnel setup request; GTP-U tunnel setup response; GTP-U header compression; GTP-U error reporting; GTP-U path management. Note: the retrieved text does not describe this layer for the procedure.

##### 2.2.2.2 QoS

**Purpose.** The QoS layer ensures that IMS emergency services are established with prioritized and reserved QoS parameters, enabling emergency call handling with guaranteed priority and pre-emption capabilities as defined by local operator policies. [37]  

**Network functions and interfaces.** The SMF (in the V-SMF or local network) configures initial QoS parameters for emergency services; the PCRF derives and provisions QoS rules based on IMS service information and emergency APN matching; the PCEF and PCF execute QoS rule and PCC rule provisioning at session establishment. [38][39][40]  

**Message flow.**  
1. PCRF -> PCEF: CCA command (with CC-Request-Type AVP set to "INITIAL_REQUEST" and Called-Station-Id AVP matching an Emergency APN) ([39])  
3. BBERF -> PCRF: Gx experimental result code response (if provisioning fails) ([38])  
5. SMF -> PCF: Request for PCC Rules (with "repPolicyCtrlReqTriggers" attribute set to "RES_MO_RE") ([40])  
6. PCF -> SMF: HTTP "403 Forbidden" response (with "cause" attribute set to "ERROR_TRAFFIC_MAPPING_INFO_REJECTED") ([40])  

**Mechanisms.** The QoS layer relies on reserved ARP values for emergency services, which are used to prioritize emergency sessions within the network. [41] When an IMS emergency session is prioritized, the Priority-Level AVP in the QoS Rule is assigned a value reserved for operator domain use of IMSEmergency sessions, ensuring that emergency calls are given higher priority. [38][39][40] The pre-emption capability and vulnerability are also configured per local policy when the IP-CAN Type AVP is set to "3GPP-EPS", enabling emergency sessions to preempt other traffic when necessary. [38][39]  

**Key parameters and conditions.**  
- Priority-Level AVP: mandatory; assigned to a value reserved for operator domain use of IMSEmergency sessions if emergency session is prioritized [38][39][40]  
- Pre-emption-Capability AVP: conditional; assigned only if IP-CAN Type AVP is set to "3GPP-EPS" [38][39]  
- Pre-emption-Vulnerability AVP: conditional; assigned only if IP-CAN Type AVP is set to "3GPP-EPS" [38][39]  
- Called-Station-Id AVP: mandatory; must match one of the Emergency APNs in the configurable list [39]  
- CC-Request-Type AVP: mandatory; must be set to "INITIAL_REQUEST" [39]  

**Specifications.** Stage 2 TS 23.501 v18.12.0 §5.16.4.6; Stage 3 TS 29.212 v18.2.0 4a.5.12.1.2.2; Stage 3 TS 29.212 v18.2.0 4a.5.12.1.2.1; Stage 3 TS 29.512 v18.13.0 §4.2.3.9.1 [37][38][39][40]  

**Release and implementation notes.** For IMS emergency services prior to Rel-18, dynamic PCC support was not required, and the PDN GW set the ARP value reserved for emergency services based on Emergency APN usage. [42] In Rel-18, the PCRF and PCF perform QoS rule and PCC rule provisioning dynamically, and the SMF cancels its inactivity timer upon successful provisioning of emergency QoS flows. [40] The BBERF rejects any UE-initiated resource reservation requests for emergency services with a DIAMETER_ERROR_TRAFFIC_MAPPING_INFO_REJECTED error. [38]

_Check: 2 line(s) removed; unverified terms: QoS Rule provisioning request, PCC Rule provisioning request (not found in the sources)._

_Search terms (curated): QoS for emergency services; ARP reserved for emergency with pre-emption capability; 5QI 5 IMS signalling and 5QI 1 voice for emergency._

##### 2.2.2.3 Policy enforcement

**Purpose.** The policy enforcement layer ensures that IMS emergency sessions are restricted to emergency destinations, IMS signalling, and user location retrieval, and that no other services are served or allowed in the session. It enforces these restrictions through policy decisions made by the PCF based on the DNN or APN, without requiring subscription checks and using locally configured operator policies instead. [34]

**Network functions and interfaces.** The PCF and the SMF are involved, with the PCF providing policy decisions to the SMF via the Npcf_SMPolicyControl service. [IM]

**Message flow.**  

**Mechanisms.** The PCF detects emergency sessions when the DNN in the request matches a configured emergency DNN list. It then provisions PCC Rules that restrict traffic to emergency services such as P-CSCF, DHCP, DNS, and SUPL addresses, as required by local operator policies. The PCF assigns a priority level in the ARP attribute, which may be a reserved value for IMS emergency use, and may assign preemption capabilities based on local policy when 3GPP access is indicated. These mechanisms ensure that emergency sessions are isolated and prioritized, and that only emergency-related traffic is allowed. [34]

**Key parameters and conditions.**  
- dnn: mandatory; must match one of the configured emergency DNNs to trigger emergency session handling [35]  
- supi: optional; may be included if available, otherwise PEI is provided with "invalidSupi" set to "true" [35]  
- pei: conditional; included if SUPI is unavailable or unauthenticated [35]  
- accessType: conditional; if set to "3GPP_ACCESS", preemption capabilities are assigned based on local policy [35]  

**Specifications.** Stage 2 TS 23.503 §6.1.3.10 and Stage 3 TS 29.512 §4.2.2.9 define the policy enforcement for IMS emergency sessions. [34][35]

**Release and implementation notes.** The procedure applies only to PLMNs or SNPNs in non-roaming cases. IMS emergency services are not supported for SNPN when UE accesses via NWu over a PLMN. The PCF does not perform subscription checks and relies solely on locally configured operator policies. [34][35]

_Check: 2 line(s) removed; unverified terms: HTTP POST message to Npcf_SMPolicyControl including "dnn" attribute with Emergency DNN value, Response message with PCC Rules provisioning for emergency session access, including "authDefQos" and "arp" attributes as per operator policy (not found in the sources)._

_Search terms (suggested by the model): 3GPP TS 24.283; 3GPP TS 29.329; 3GPP TS 29.331; 3GPP TS 29.332; 3GPP TS 29.333._

### 2.3 5G core network service interfaces

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 29.500 v18.10.0; TS 29.501 v18.7.0; TS 29.504 v18.13.0; TS 29.510 v18.11.0; TS 29.520 v18.15.0; TS 29.522 v18.13.0. Search terms (suggested by the model): 3GPP TS 24.281; 3GPP TS 29.331; 3GPP TS 29.513; 3GPP TS 29.514; 3GPP TS 29.515. Note: the retrieved text does not describe this layer for the procedure.

## 3 Service layer procedure

### 3.1 Ims service layer procedures

**Applicable to this procedure.** The service layer procedure handles emergency session establishment by enabling the UE to perform initial emergency registration with an "sos" SIP URI parameter and managing independent handling of emergency call signalling and media, as specified in [1].

**Purpose.** The ims service layer procedures in the IMS emergency call procedure ensure that emergency sessions are established with appropriate domain selection, emergency registration, and location retrieval, enabling the UE to initiate an emergency call even without full IMS registration. It supports emergency session establishment by detecting emergency service intent and routing the session to the correct PSAP via the E-CSCF. [43][44][1][45]

**Network functions and interfaces.** The UE, P-CSCF, E-CSCF, and LRF are involved in the procedure. The LRF retrieves location information for the UE and provides routing and location parameters to the E-CSCF. The P-CSCF detects emergency session intent and routes the session to the E-CSCF. The E-CSCF routes the emergency request to the PSAP. [43][45]

**Message flow.**  
1. UE -> P-CSCF: REGISTER (with "sos" SIP URI parameter in Contact header) [1]  
2. UE -> P-CSCF: SIP INVITE (with emergency service indication) [45]  
3. P-CSCF -> E-CSCF: SIP INVITE (with emergency service indication and UE identity) [45]  
4. E-CSCF -> PSAP: SIP INVITE (with routing information and location parameters) [43]  

**Mechanisms.** The emergency registration mechanism ensures that the UE performs an initial emergency registration prior to sending emergency session requests, including the inclusion of a "sos" SIP URI parameter in the Contact header to indicate emergency service use. This registration is independent of other IM CN subsystem registrations and handles emergency signalling and media separately. The LRF retrieves location information from the UE and provides routing and location parameters to the E-CSCF, enabling accurate PSAP routing and location delivery. The domain selection rules determine the preferred domain (CS or PS) for emergency session attempts based on UE attach status and network support for emergency services. [43][44][1][45]

**Key parameters and conditions.**  
- "sos" SIP URI parameter: mandatory in the Contact header of the REGISTER request for initial emergency registration [1]  
- Emergency service indication: mandatory in the SIP INVITE request when the UE detects an emergency session [45]  
- TEL-URI: optional; if present in the request, validity is checked; if absent and known from emergency registration, it is provided to E-CSCF [45]  

**Specifications.** Stage 2: TS 23.167 v18.2.0 (Rel-18) §H.5 [44][44], §6.2.3 [43], §7.3 [45]; Stage 3: TS 24.229 v18.11.0 (Rel-18) §5.1.6.2 [1]  

**Release and implementation notes.** The domain selection rules allow for implementation options such as attempting a second emergency session in a different 3GPP RAT if the first attempt fails, and the UE may make a third attempt using CS if all PS attempts fail. The behaviour in limited service state is defined in other 3GPP specifications and supported by the broadcast of the ims-EmergencySupport bit. [44][44][45]

_Search terms (curated): emergency P-CSCF detection of emergency session; E-CSCF routing to PSAP; LRF location retrieval; initial emergency registration; emergency session set-up without registration; SIP INVITE with urn:service:sos; location information in emergency INVITE; PSAP callback; UE detectable and non UE detectable emergency session; EATF emergency access transfer; PSAP connected via GSTN or IP; domain priority and selection for emergency session attempts._

### 3.2 Location procedures

**Applicable to this procedure.** The IMS emergency location procedure, as described in [2], enables the ECS to determine the appropriate PSAP/EC and allocate an ESQK for routing the emergency call, forming part of the session establishment process.

**Purpose.** The Location procedures layer enables the retrieval and use of UE location information for emergency call routing, either from the UE or from the network, and supports location verification for regulatory services such as emergency calls or NR satellite access. [46] It ensures that location data is available to determine the appropriate Public Safety Answering Point (PSAP) or emergency service provider. [47]

**Network functions and interfaces.** The AMF (Access and Mobility Management Function) initiates location requests to the LMF (Location Management Function) when verifying UE location for emergency services or NR satellite access. [48] The MME (Mobility Management Entity) sends a Location Request to the E-SMLC (Emergency Service Management and Location Control Function) when initiating emergency attach or verifying UE location. [47] The E-CSCF (Emergency Call Serving Control Function) receives location information from the UE or network and redirects the emergency call to the appropriate PSAP/EC. [2]

**Message flow.**  
1. AMF -> LMF: Nlmf_Location_DetermineLocation service operation (LCS Correlation identifier, serving cell identity, indication of regulatory service, UE positioning capability, indication of PLMN area allowance if needed) [48]  
2. MME -> E-SMLC: Location Request message (type of location information, requested QoS, serving cell identity, coarse location information for satellite access, UE capability to support LPP, indication of country requirement if needed) [47]  

**Mechanisms.** The Network Induced Location Request (NI-LR) mechanism allows the AMF or MME to initiate a location request when an emergency session is established or when UE location verification is required. [46] This mechanism enables the network to determine the UE’s location via the LMF or E-SMLC, which may involve positioning procedures or mapping location to a geographical area. [48] The E-CSCF uses location information from the UE or network to route the emergency call to the correct PSAP/EC via a SIP redirect with ESRN/ESQK. [2] The ESRN/ESQK is used in the INVITE message to ensure the call is properly redirected and to support session establishment. [2]

**Key parameters and conditions.**  
- LCS Correlation identifier: mandatory; used to correlate location requests across services [48]  
- Serving cell identity: mandatory; includes identity of primary cell in master and secondary RAN nodes when available [48]  
- Indication of regulatory service: mandatory; indicates emergency service or location verification for satellite access [48]  
- UE positioning capability: optional; included when available [48]  
- Indication of PLMN area allowance: optional; included when AMF needs to verify PLMN operation area [48]  
- Coarse location information: optional; included when satellite access is involved [47]  
- Country requirement indication: optional; included when MME needs to know UE country [47]  
- UE capability to support LPP: mandatory; provided by UE during emergency attach [47]

**Specifications.** Stage 2 TS 23.273 v18.12.0 (Rel-18) §4.1a.1 for NI-LR; Stage 2 TS 23.273 v18.12.0 (Rel-18) §6.10.1 for 5GC-NI-LR; Stage 2 TS 23.271 v18.0.0 (Rel-18) §9.1.7 for PS-NI-LR; Stage 2 TS 23.271 v18.0.0 (Rel-18) §9.1.17.0 for EPC-NI-LR; Stage 2 TS 23.167 v18.2.0 (Rel-18) §D.1 for ECS redirecting IMS emergency call; Stage 2 TS 23.167 v18.2.0 (Rel-18) §7.6.1 for acquiring location information in emergency calls. [46][48][49][47][2][50]

**Release and implementation notes.** The 5GC-NI-LR procedure is conditional on the trigger type (e.g., emergency registration or LCS verification), with step 2 being mandatory only for NR satellite access location verification. [48] The AMF may optionally request UE-related analytics from NWDAF to assist with location verification. [48] The MME must use the same E-SMLC throughout the session after selection. [47] The inclusion of specific location information in messages is optional and depends on UE capability and network configuration. [47] The use of ESRN/ESQK in redirect messages is defined in the ECS redirecting procedure but not in the message format details. [2]

_Check: 4 line(s) removed; unverified terms: Invite message with emergency number and UE location information, SIP response with ESRN/ESQK in Contact field to redirect emergency call, INVITE message with ESRN/ESQK, Event Notification message indicating emergency call termination (not found in the sources)._

_Search terms (curated): IMS emergency location procedure; NI-LR network induced location request; emergency MT-LR; location continuity for emergency._

## 4 Operations and management layer procedures

**Not applicable, according to the indexed specifications.** The sources do not describe any role for the operations and management layer procedures in the IMS emergency call procedure, as none of the listed sources relate to emergency call handling or IMS-specific emergency services.

Searched: TS 23.501 v18.12.0 §5.25; TS 28.313 v18.2.0; TS 28.541 v18.15.0; TS 28.550 v18.6.0; TS 28.552 v18.12.0; TS 28.554 v18.9.0; TS 32.401 v18.0.0; TS 32.404 v18.3.0; TS 32.432 v18.0.0; TS 32.436 v18.0.0; TS 32.522 v11.7.0; TS 36.314 v18.0.0; TS 38.314 v18.0.0. Search terms (suggested by the model): 3GPP TS 24.229; 3GPP TS 24.239; 3GPP TS 24.274; 3GPP TS 24.284; 3GPP TS 24.285.

## 5 Charging procedures

**Not applicable, according to the indexed specifications.** The sources describe converged charging procedures for session and event-based services, including quota management and notifications, but do not mention any involvement of charging procedures in IMS emergency calls.

Searched: TS 23.203 v18.0.0; TS 23.501 v18.12.0 §5.12; TS 23.502 v18.14.0 §4.16.8; TS 23.502 v18.14.0 §4.4.4; TS 23.503 v18.12.0; TS 29.244 v18.10.0; TS 32.240 v18.9.0; TS 32.291 v18.13.0; TS 32.298 v18.10.0; TS 32.299 v18.0.0.

## 6 Legal intercept procedures

**Not applicable, according to the indexed specifications.** no text in the mapped specifications relates this layer to the procedure (nearest distance 1.07)

Searched: TS 23.501 v18.12.0 §5.2.7.

## Sources

[1] TS 24.229 v18.11.0 (Rel-18) §5.1.6.2 Initial emergency registration  
[2] TS 23.167 v18.2.0 (Rel-18) §D.1 ECS redirecting IMS emergency call  
[3] TS 38.321 v18.10.0 (Rel-18) §5.1.1 Random Access procedure initialization  
[4] TS 36.321 v18.5.0 (Rel-18) §5.1.1 Random Access Procedure initialization  
[5] TS 38.321 v18.10.0 (Rel-18) §5.1.1a Initialization of variables specific to Random Access type  
[6] TS 38.331 v18.11.0 (Rel-18) §5.3.3.1 General  
[7] TS 38.331 v18.11.0 (Rel-18) §5.3.3.3 Actions related to transmission of RRCSetupRequest message  
[8] TS 38.300 v18.11.0 (Rel-18) §16.5.5 Barring exemption for emergency calls  
[9] TS 38.300 v18.11.0 (Rel-18) §16.6.1 General  
[10] TS 36.300 v18.8.0 (Rel-18) §23.1.1 IMS Emergency Call  
[11] TS 36.413 v18.4.0 (Rel-18) §8.2.1.2 Successful Operation, step 1,2,3,4,5,6  
[12] TS 38.413 v18.11.0 (Rel-18) §8.2.1.2 Successful Operation  
[13] TS 38.413 v18.11.0 (Rel-18) §8.2.1.2 Successful Operation, step 2,1  
[14] TS 38.413 v18.11.0 (Rel-18) §8.3.1.1 General  
[15] TS 38.413 v18.11.0 (Rel-18) §9.3.1.26 Emergency Fallback Indicator  
[16] TS 33.501 v18.12.0 (Rel-18) §10.2.1.3 UE in RM-REGISTERED state requests a PDU Session for IMS Emergency services  
[17] TS 33.501 v18.12.0 (Rel-18) §10.2.2.2 UE sets up an IMS Emergency session with emergency registration  
[18] TS 33.501 v18.12.0 (Rel-18) §10.2.2.1 General  
[19] TS 33.401 v18.3.0 (Rel-18) §15.2.1.2 UE and MME share a current security context  
[20] TS 24.501 v18.14.0 (Rel-18) §5.5.1.2.1 General  
[21] TS 24.501 v18.14.0 (Rel-18) §5.5.1.2.6 Initial registration for emergency services not accepted by the network  
[22] TS 24.501 v18.14.0 (Rel-18) 5.5.1.2.6A Initial registration for initiating an emergency PDU session not accepted by the network  
[23] TS 23.502 v18.14.0 (Rel-18) §4.12.2.3 Emergency Registration for untrusted non-3GPP Access  
[24] TS 24.301 v18.9.0 (Rel-18) §5.3.7 Handling of the Local Emergency Numbers List and the Extended Local Emergency Numbers List  
[25] TS 23.501 v18.12.0 (Rel-18) §5.16.4.11 Emergency Services Fallback  
[26] TS 38.300 v18.11.0 (Rel-18) §16.5.4 Fallback  
[27] TS 23.216 v18.0.0 (Rel-18) §4.2.7.2 5G-SRVCC for IMS emergency sessions  
[28] TS 23.216 v18.0.0 (Rel-18) §6.5.5 Emergency PDU session establishment and release procedure for SRVCC  
[29] TS 23.502 v18.14.0 (Rel-18) §4.3.2.2.1 Non-roaming and Roaming with Local Breakout, step 1  
[30] TS 23.501 v18.12.0 (Rel-18) §5.16.4.5 SMF and UPF selection function for Emergency Services  
[31] TS 23.501 v18.12.0 (Rel-18) §5.16.4.9 Handling of PDU Sessions for Emergency Services  
[32] TS 24.501 v18.14.0 (Rel-18) §6.4.1.3 UE-requested PDU session establishment procedure accepted by the network  
[33] TS 24.501 v18.14.0 (Rel-18) §6.4.1.7 Abnormal cases on the network side  
[34] TS 23.503 v18.12.0 (Rel-18) §6.1.3.10 IMS emergency session support  
[35] TS 29.512 v18.13.0 (Rel-18) §4.2.2.9 IMS Emergency Session Support  
[36] TS 23.401 v18.8.0 (Rel-18) §4.3.12.6 PCC for Emergency Services  
[37] TS 23.501 v18.12.0 (Rel-18) §5.16.4.6 QoS for Emergency Services  
[38] TS 29.212 v18.2.0 (Rel-18) 4a.5.12.1.2.2 Provisioning of QoS Rules for Emergency services  
[39] TS 29.212 v18.2.0 (Rel-18) 4a.5.12.1.2.1 Provisioning of QoS Rules at Gxx session establishment  
[40] TS 29.512 v18.13.0 (Rel-18) §4.2.3.9.1 Provisioning of PCC rule  
[41] TS 23.203 v18.0.0 (Rel-18) §6.1.10.2 PCC Rule Authorization and QoS rule generation  
[42] TS 23.401 v18.8.0 (Rel-18) §4.3.12.5 QoS for Emergency Services  
[43] TS 23.167 v18.2.0 (Rel-18) §6.2.3 Location Retrieval Function  
[44] TS 23.167 v18.2.0 (Rel-18) §H.5 Domain Priority and Selection Rules for Emergency Session Attempts  
[45] TS 23.167 v18.2.0 (Rel-18) §7.3 Emergency Session Establishment in the Serving IMS network  
[46] TS 23.273 v18.12.0 (Rel-18) 4.1a.1 Network Induced Location Request (NI-LR)  
[47] TS 23.271 v18.0.0 (Rel-18) §9.1.17.0 General  
[48] TS 23.273 v18.12.0 (Rel-18) §6.10.1 5GC-NI-LR Procedure, step 1,2,3  
[49] TS 23.271 v18.0.0 (Rel-18) §9.1.7 Packet Switched Network Induced Location Request (PS-NI-LR)  
[50] TS 23.167 v18.2.0 (Rel-18) §7.6.1 Acquiring location information from the UE or the network, step 1,2,3,4,5  
[IM] Interface map (input/spec_structure.yaml)  

_Citation check: 1 citation(s) to non-existent sources were removed._

## Run statistics

**Total run time:** 8 min 47 s (527.3 s)  
**Total tokens:** 1,190,149 (1,173,166 input, 16,983 output)

| Stage | Calls | Input tokens | Output tokens | Time (s) |
|---|---:|---:|---:|---:|
| Embedding | 108 | 2,151 | 0 | 1.8 |
| Reranking | 121 | 1,046,877 | 0 | 73.1 |
| LLM: section writer | 19 | 80,705 | 16,541 | 296.4 |
| LLM: search-term expansion | 10 | 1,528 | 249 | 5.9 |
| LLM: relevance judge | 7 | 29,468 | 14 | 21.9 |
| LLM: applicability | 4 | 12,437 | 179 | 13.3 |
| **Total** | **269** | **1,173,166** | **16,983** | **412.3** |

_Input tokens: prompts sent to the LLM, texts embedded, query-passage pairs reranked. Output tokens: text generated by the LLM. Stage time is time spent in that model; the rest of the run time is loading models, searching the index and the checks._
