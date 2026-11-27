# UE requested PDU session establishment: structured explanation

**Release:** Rel-18 · **Model:** qwen2.5:7b-instruct · **Generated:** 2026-11-20 17:47

> Each section covers one layer of the 3GPP procedure layout. Statements cite the numbered sources at the end. This text is machine-generated: check it against the cited clauses before relying on it.

## Layout coverage

| Section | Layer | Applicability | Status |
|---|---|---|---|
| 1.1 | access stratum procedure (radio access procedure) > physical layer access setup and MAC setup procedures | Always | No specification mapped |
| 1.2 | access stratum procedure (radio access procedure) > RRC procedures | Always | No specification mapped |
| 1.3 | access stratum procedure (radio access procedure) > RAN to core interface procedure | Always | No specification mapped |
| 2.1.1 | non access stratum procedure > mobility management procedure > access and authentication | Always | Explained |
| 2.1.2 | non access stratum procedure > mobility management procedure > registration | Always | Not found in the retrieved text |
| 2.1.3 | non access stratum procedure > mobility management procedure > mobility | Always | Explained |
| 2.2.1.1 | non access stratum procedure > session management procedures > control path > session setup | Always | Explained |
| 2.2.1.2 | non access stratum procedure > session management procedures > control path > session policy | Always | Explained |
| 2.2.2.1 | non access stratum procedure > session management procedures > data path > GTPU tunnel setup | Always | Explained |
| 2.2.2.2 | non access stratum procedure > session management procedures > data path > QoS | Always | Explained |
| 2.2.2.3 | non access stratum procedure > session management procedures > data path > policy enforcement | Always | Explained |
| 3.1 | service layer procedure > ims service layer procedures | **Not applicable** | Not applicable |
| 4 | operations and management layer procedures | **Not applicable** | Not applicable |
| 5 | charging procedures | **Not applicable** | Not applicable |
| 6 | legal intercept procedures | **Not applicable** | Not applicable |

_Applicability: "Always" layers take part in every system procedure; the others are selectively applicable and are decided per procedure from the retrieved specifications._

_"Not applicable" means the indexed specifications do not show the layer taking part. A layer defined mainly in specifications that are not indexed (for example charging in TS 32.255, lawful interception in TS 33.127 and TS 33.128) can be reported as not applicable although it applies. Index those specifications and map them to the layer to decide it properly._

## Selectively applicable layers

- **3.1 Ims service layer procedures:** **Not applicable, according to the indexed specifications.** The sources describe procedures related to PDU session establishment for IMS voice over PS, but do not indicate that the "ims service layer procedures" layer is involved in the general UE requested PDU session establishment procedure.
- **4 Operations and management layer procedures:** **Not applicable, according to the indexed specifications.** The operations and management layer procedures are not directly involved in the UE requested PDU session establishment as described in the sources, which focus on the propagation of trace requirements and QoE measurement configuration.
- **5 Charging procedures:** **Not applicable, according to the indexed specifications.** The sources describe charging procedures mainly in the context of usage reporting, pausing charging, and interactions with the CHF, but do not indicate any direct involvement in the UE requested PDU session establishment procedure.
- **6 Legal intercept procedures:** **Not applicable, according to the indexed specifications.** The sources describe that legal intercept procedures are not part of every system procedure and do not specify their involvement in UE requested PDU session establishment.

## 1 Access stratum procedure (radio access procedure)

### 1.1 Physical layer access setup and MAC setup procedures

_No indexed specification is mapped to this layer in specs.yaml._

### 1.2 RRC procedures

_No indexed specification is mapped to this layer in specs.yaml._

### 1.3 RAN to core interface procedure

_No indexed specification is mapped to this layer in specs.yaml._

## 2 Non access stratum procedure

### 2.1 Mobility management procedure

#### 2.1.1 Access and authentication

**Purpose.** The access and authentication layer handles the security mode control procedure initiated by the AMF to ensure the UE is authenticated and the security context is established for the PDU session establishment. [1]

**Network functions and interfaces.** The AMF initiates the procedure through the N1 interface with the UE. [2]

**Message flow.**
1. **AMF** -> **UE**: **SECURITY MODE COMMAND** (ngKSI, 5G-IA0, 5G-EA0, type of security context flag) [3][2]
2. **UE** -> **AMF**: **SECURITY MODE COMPLETE** (5G-IA0, 5G-EA0, ABBA) [3]

**Key parameters and conditions.**
- **ngKSI**: mandatory, unless the AMF uses "000" for emergency PDU sessions.
- **5G-IA0 and 5G-EA0**: mandatory, unless the AMF uses "null integrity protection algorithm" for emergency PDU sessions.
- **type of security context flag**: mandatory, indicating whether the context is mapped or native. [3][2]

**Specifications.** Stage 3 TS 24.501 [3, 2].

**Release and implementation notes.** The procedure is specific to Rel-18 and may involve horizontal key derivation or the use of EAP-success messages for emergency PDU sessions. [2][2]

#### 2.1.2 Registration

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.501 v18.12.0 §5.3.2; TS 23.501 v18.12.0 §5.3.3; TS 23.502 v18.14.0 §4.12.2; TS 23.502 v18.14.0 §4.2.2; TS 24.501 v18.14.0 §5.5. Note: the retrieved text does not describe this layer for the procedure.

#### 2.1.3 Mobility

**Purpose.** The mobility layer handles the mobility management procedures for the UE to request the establishment of a PDU session, ensuring that the UE can access the required services while respecting resource limitations and mobility constraints. [4]

**Network functions and interfaces.** The procedure involves the UE and the AMF, interacting via the N1 NAS reference point. [IM]

**Message flow.**
1. UE -> AMF: CONTROL PLANE SERVICE REQUEST (List Of PDU Sessions To Be Activated, List Of Allowed PDU Sessions, 5G-S-TMSI, Uplink data status IE, UE request type IE, Service type, Paging restriction IE) [5, 6, 7]

**Key parameters and conditions.**
- List Of PDU Sessions To Be Activated: optional, depending on whether the Service Request is for user data or signalling only.
- List Of Allowed PDU Sessions: optional, used when the Service Request is triggered by a paging or NAS Notification for non-3GPP access.
- Uplink data status IE: optional, indicating pending user data for specific PDU sessions.
- UE request type IE: mandatory, indicating the type of request (e.g., NAS signalling connection release, rejection of paging).
- Service type: mandatory, indicating the type of service (e.g., emergency services, mobile originating request).
- Paging restriction IE: optional, depending on the UE's implementation and the current state. [5, 6, 7]

**Specifications.** Stage 3 TS 24.501 [5, 7] and Stage 2 TS 23.502 [6] define the CONTROL PLANE SERVICE REQUEST message and its parameters. [5, 6, 7]

**Release and implementation notes.** The procedure allows for flexibility in handling emergency services and paging responses, with specific conditions for different UE states and access types. The sources leave some parameters to implementation, such as the exact conditions for including the Uplink data status IE and the value of the back-off timer. [5, 7]

### 2.2 Session management procedures

#### 2.2.1 Control path

##### 2.2.1.1 Session setup

**Purpose.** The session setup layer is responsible for establishing the session management context between the SMF and the AMF, ensuring the PDU session is configured and ready for data transmission. [8]

**Network functions and interfaces.** The entities involved are the AMF and the SMF, communicating over the N11 reference point. [8]

**Message flow.**
1. AMF -> SMF: Nsmf_PDUSession_CreateSMContext Request (SUPI, selected DNN, S-NSSAI(s), PDU Session ID, Request Type) [9]
2. SMF -> AMF: Nsmf_PDUSession_CreateSMContext Response (Cause, SM Context ID or N1 SM container (PDU Session Reject (Cause))) [10]

**Key parameters and conditions.**
- PDU Session ID: mandatory, uniquely identifying the PDU session.
- Request Type: mandatory, indicating the type of request (e.g., initial, existing PDU session, emergency). [9]

**Specifications.** Stage 2 TS 23.502, clauses 4.3.2.2.1 and 4.3.2.3; Stage 3 TS 29.502, §5.2.1 and §5.2.2.2.1. [8, 10, 9]

**Release and implementation notes.** The procedure is defined for Rel-18, but the specifics of handling alternative S-NSSAI and HPLMN S-NSSAI are implementation-dependent. [9, 8]

##### 2.2.1.2 Session policy

**Purpose.** The session policy layer manages the establishment and modification of policies for a PDU session, ensuring that the policies are correctly applied and updated based on the UE's requests and the network's requirements. [11]

**Network functions and interfaces.** The entities involved are the Session Management Function (SMF) and the Policy Control Function (PCF). The reference point between them is Npcf_SMPolicyControl. [IM]

**Message flow.**
1. SMF -> PCF: Npcf_SMPolicyControl_Create (PDU Session information) [11]
2. PCF -> SMF: Npcf_SMPolicyControl_Create response (Policy information) [11]
3. PCF -> SMF: Npcf_SMPolicyControl_UpdateNotify (Updated policy information) [12]
4. SMF -> PCF: Npcf_SMPolicyControl_UpdateNotify response [12]

**Key parameters and conditions.**
- PDU Session information: mandatory, includes details about the PDU session as specified in clause 5.2.5.4.2 of TS 23.502 [13]
- Updated policy information: optional, based on the PCF's decision in step 3 of the PCF initiated SM Policy Association Modification procedure [12]

**Specifications.** Stage 2 TS 23.502 [11, 13, 12], Stage 3 TS 29.512 [IM]

**Release and implementation notes.** The procedure is defined for Rel-18, and the specifics of the policy decision and updates are left to the implementation as per the specifications. [11, 12]

#### 2.2.2 Data path

##### 2.2.2.1 GTPU tunnel setup

**Purpose.** The GTPU tunnel setup layer establishes the GTP-U tunnels between the UPF and the NG-RAN for the PDU session, ensuring data can be transmitted between them. [14]

**Network functions and interfaces.** The entities involved are the SMF and the UPF, interacting over the N4 reference point. [14]

**Message flow.**
1. SMF -> UPF: N4 Session Establishment Request (N4 session ID) [14]
2. UPF -> SMF: N4 Session Establishment Response (N4 session ID, requested CN Tunnel Info) [15]

**Key parameters and conditions.**
- N4 session ID: mandatory, uniquely identifying the session. [14, 15]
- CN Tunnel Info: mandatory, provided by the UPF to the SMF. [14, 16]

**Specifications.** Stage 2 TS 23.501 [14, 16, 15] and Stage 3 TS 29.244 [IM] define the N4 Session Establishment/Modification procedures and messages. [14, 15]

**Release and implementation notes.** The behavior of constructing and forwarding end marker packets is up to the implementation, as specified in [17, 18]. [17, 18]

##### 2.2.2.2 QoS

**Purpose.** The QoS layer defines the establishment and management of QoS rules and QoS flows for a PDU session, ensuring that the UE receives the appropriate traffic forwarding treatment based on the QoS requirements. [19]

**Network functions and interfaces.** The QoS layer involves the SMF, AMF, and UE. The interfaces between these entities are N1 (between AMF and UE) and N2 (between SMF and AMF). [IM]

**Message flow.**
1. AMF -> UE: PDU Session Establishment Request (QoS rules, QoS Flow descriptions, session-AMBR) [19]

**Key parameters and conditions.**
- QoS rules: mandatory, associated with the QoS Flow ID (QFI) and precedence value.
- QoS Flow descriptions: mandatory, defining the QoS requirements for each QoS Flow.
- session-AMBR: mandatory, defining the maximum aggregated bit rate for the PDU session. [19]

**Specifications.** Stage 2 TS 23.501 [20], Stage 2 TS 23.502 [21], Stage 2 TS 23.501 [22], Stage 2 TS 23.501 [23], Stage 2 TS 23.501 [24].

**Release and implementation notes.** The QoS rules and QoS Flow descriptions are dynamically assigned or pre-configured, and the QFI is used to identify the QoS Flow within the PDU session. The default QoS rule is required for the PDU session and provides Non-GBR QoS Flow characteristics. [19]

_Check: 3 line(s) removed; unverified terms: Nsmf_PDUSession_CreateSMContext, PDU Session Establishment Accept, Nsmf_PDUSession_CreateSMContext Request, Nsmf_PDUSession_CreateSMContext Response (not found in the sources)._

##### 2.2.2.3 Policy enforcement

**Purpose.** The policy enforcement layer ensures that the traffic handling policies, as defined by the PCC rules, are enforced at the UPF when a PDU session is established. [25]

**Network functions and interfaces.** The entities involved are the SMF and the UPF, interacting via the N4 interface. [IM]

**Message flow.**
1. SMF -> UPF: PDR (if application identifier is configured in UPF) [25]
2. SMF -> UPF: Traffic steering policy identifier(s) (if configured in UPF) [25]
3. SMF -> UPF: Service data flow filter(s) (if configured in UPF) [25]
4. SMF -> UPF: Traffic handling policies (predefined QER(s), FAR(s), URR(s)) (if configured in UPF) [25]

**Key parameters and conditions.**
- Application identifier: optional, if configured in UPF.
- Traffic steering policy identifier(s): optional, if configured in UPF.
- Service data flow filter(s): optional, if configured in UPF.
- Traffic handling policies: optional, if configured in UPF.

**Specifications.** Stage 2 TS 23.501 v18.12.0 (Rel-18) §5.8.2.8.1 Activation/Deactivation of predefined PCC rules. [25]

**Release and implementation notes.** The sources do not specify the exact implementation details of how the SMF decides which policies to activate, but this decision is based on the configuration of the PCC rules and the location of the traffic detection filters and traffic handling policies. [25]

## 3 Service layer procedure

### 3.1 Ims service layer procedures

**Not applicable, according to the indexed specifications.** The sources describe procedures related to PDU session establishment for IMS voice over PS, but do not indicate that the "ims service layer procedures" layer is involved in the general UE requested PDU session establishment procedure.

Searched: TS 23.501 v18.12.0 §5.16.3; TS 23.501 v18.12.0 §5.16.4; TS 23.502 v18.14.0 §4.13.4; TS 23.502 v18.14.0 §4.13.6.

## 4 Operations and management layer procedures

**Not applicable, according to the indexed specifications.** The operations and management layer procedures are not directly involved in the UE requested PDU session establishment as described in the sources, which focus on the propagation of trace requirements and QoE measurement configuration.

Searched: TS 23.501 v18.12.0 §5.25.

## 5 Charging procedures

**Not applicable, according to the indexed specifications.** The sources describe charging procedures mainly in the context of usage reporting, pausing charging, and interactions with the CHF, but do not indicate any direct involvement in the UE requested PDU session establishment procedure.

Searched: TS 23.501 v18.12.0 §5.12; TS 23.502 v18.14.0 §4.16.8; TS 23.502 v18.14.0 §4.4.4.

## 6 Legal intercept procedures

**Not applicable, according to the indexed specifications.** The sources describe that legal intercept procedures are not part of every system procedure and do not specify their involvement in UE requested PDU session establishment.

Searched: TS 23.501 v18.12.0 §5.2.7.

## Sources

[1] TS 24.501 v18.14.0 (Rel-18) §5.4.1.3.7 Abnormal cases  
[2] TS 24.501 v18.14.0 (Rel-18) §5.4.2.2 NAS security mode control initiation by the network  
[3] TS 24.501 v18.14.0 (Rel-18) §5.4.2.3 NAS security mode command accepted by the UE  
[4] TS 24.501 v18.14.0 (Rel-18) §5.6.1.1 General  
[5] TS 24.501 v18.14.0 (Rel-18) §5.6.1.2.2 UE is using 5GS services with control plane CIoT 5GS optimization  
[6] TS 23.502 v18.14.0 (Rel-18) §4.2.3.2 UE Triggered Service Request, step 1  
[7] TS 24.501 v18.14.0 (Rel-18) §5.6.1.2.1 UE is not using 5GS services with control plane CIoT 5GS optimization  
[8] TS 29.502 v18.12.0 (Rel-18) §5.2.1 Service Description  
[9] TS 23.502 v18.14.0 (Rel-18) §4.3.2.2.1 Non-roaming and Roaming with Local Breakout, step 3  
[10] TS 23.502 v18.14.0 (Rel-18) §4.3.2.2.1 Non-roaming and Roaming with Local Breakout, step 5,6,7a  
[11] TS 23.502 v18.14.0 (Rel-18) §4.16.4 SM Policy Association Establishment, step 4,5  
[12] TS 23.502 v18.14.0 (Rel-18) §4.16.5.2 PCF initiated SM Policy Association Modification, step 4,5  
[13] TS 23.502 v18.14.0 (Rel-18) §4.16.4 SM Policy Association Establishment, step 1  
[14] TS 23.501 v18.12.0 (Rel-18) §5.8.2.3.3 Management of CN Tunnel Info in the UPF  
[15] TS 23.502 v18.14.0 (Rel-18) §4.3.2.2.1 Non-roaming and Roaming with Local Breakout, step 10b  
[16] TS 23.501 v18.12.0 (Rel-18) §5.8.2.3.1 General  
[17] TS 23.501 v18.12.0 (Rel-18) §5.8.2.9.1 UPF Constructing the "End marker" Packets  
[18] TS 23.501 v18.12.0 (Rel-18) §5.8.2.9.2 SMF Constructing the "End marker" Packets  
[19] TS 24.501 v18.14.0 (Rel-18) §6.2.5.2 QoS in MA PDU session  
[20] TS 23.501 v18.12.0 (Rel-18) §5.7.1.1 QoS Flow  
[21] TS 23.502 v18.14.0 (Rel-18) §4.3.3.2 UE or network requested PDU Session Modification (non-roaming and roaming with local breakout), step 3a  
[22] TS 23.501 v18.12.0 (Rel-18) §5.7.1.4 QoS Rules  
[23] TS 23.501 v18.12.0 (Rel-18) §5.7.1.5 QoS Flow mapping  
[24] TS 23.501 v18.12.0 (Rel-18) §5.7.1.3 Control of QoS Flows  
[25] TS 23.501 v18.12.0 (Rel-18) §5.8.2.8.1 Activation/Deactivation of predefined PCC rules  
[IM] Interface map (input/spec_structure.yaml)
