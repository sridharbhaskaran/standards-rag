# UE Power Savings Mechanisms: structured explanation

**Release:** all indexed releases · **Model:** qwen3:4b-instruct-2507-q4_K_M · **Generated:** 2026-11-28 20:32

> Each section covers one layer of the 3GPP procedure layout. Statements cite the numbered sources at the end. This text is machine-generated: check it against the cited clauses before relying on it.

## Layout coverage

| Section | Layer | Applicability | Status |
|---|---|---|---|
| 1.1 | access stratum procedure (radio access procedure) > physical layer access setup and MAC setup procedures | Always | Explained |
| 1.2 | access stratum procedure (radio access procedure) > RAN layer 2 procedures | Always | Not found in the retrieved text |
| 1.3 | access stratum procedure (radio access procedure) > RRC procedures | Always | Not found in the retrieved text |
| 1.4 | access stratum procedure (radio access procedure) > RAN to core interface procedure | Always | Explained |
| 1.5 | access stratum procedure (radio access procedure) > CU-DU Split NGRAN Procedures | Always | Not found in the retrieved text |
| 2.1.1 | non access stratum procedure > mobility management procedure > access and authentication | Always | Not found in the retrieved text |
| 2.1.2 | non access stratum procedure > mobility management procedure > registration | Always | Not found in the retrieved text |
| 2.1.3 | non access stratum procedure > mobility management procedure > mobility | Always | Explained |
| 2.1.4 | non access stratum procedure > mobility management procedure > event exposure | Always | Not found in the retrieved text |
| 2.2.1.1 | non access stratum procedure > session management procedures > control path > session setup | Always | Not found in the retrieved text |
| 2.2.1.2 | non access stratum procedure > session management procedures > control path > session policy | Always | Not found in the retrieved text |
| 2.2.1.3 | non access stratum procedure > session management procedures > control path > event exposure | Always | Not found in the retrieved text |
| 2.2.2.1 | non access stratum procedure > session management procedures > data path > GTPU tunnel setup | Always | Not found in the retrieved text |
| 2.2.2.2 | non access stratum procedure > session management procedures > data path > QoS | Always | Not found in the retrieved text |
| 2.2.2.3 | non access stratum procedure > session management procedures > data path > policy enforcement | Always | Not found in the retrieved text |
| 2.3 | non access stratum procedure > 5G core network service interfaces | Always | Not found in the retrieved text |
| 3.1 | service layer procedure > ims service layer procedures | **Not applicable** | Not applicable |
| 3.2 | service layer procedure > Location procedures | **Not applicable** | Not applicable |
| 4 | operations and management layer procedures | **Not applicable** | Not applicable |
| 5 | charging procedures | **Not applicable** | Not applicable |
| 6 | legal intercept procedures | **Not applicable** | Not applicable |

_Applicability: "Always" layers take part in every system procedure; the others are selectively applicable and are decided per procedure from the retrieved specifications._

_"Not applicable" means the indexed specifications do not show the layer taking part. A layer defined mainly in specifications that are not indexed (for example charging in TS 32.255, lawful interception in TS 33.127 and TS 33.128) can be reported as not applicable although it applies. Index those specifications and map them to the layer to decide it properly._

## Selectively applicable layers

- **3.1 Ims service layer procedures:** **Not applicable, according to the indexed specifications.** The sources do not describe any interaction between the "ims service layer procedures" layer and UE power savings mechanisms; instead, they discuss PLMN change procedures, SIP signalling, NAT traversal, and security mechanisms, none of which relate to power saving functions.
- **3.2 Location procedures:** **Not applicable, according to the indexed specifications.** The sources describe location procedures, event reporting, and UE positioning capabilities, but none mention or relate to UE power savings mechanisms, including any power-saving functions or triggers within the service layer procedures.
- **4 Operations and management layer procedures:** **Not applicable, according to the indexed specifications.** The sources do not describe any role for the operations and management layer procedures in UE power savings mechanisms; instead, they refer to monitoring and measurement functions related to MIMO coverage, power saving mechanisms, and OAM performance observability, which are not tied to the operations and management layer procedures.
- **5 Charging procedures:** **Not applicable, according to the indexed specifications.** The sources describe charging procedures related to session and event-based charging, quota management, and notifications, but do not mention any connection to UE power savings mechanisms or power-saving functions for user equipment.
- **6 Legal intercept procedures:** **Not applicable, according to the indexed specifications.** no text in the mapped specifications relates this layer to the procedure (nearest distance 1.06)

## 1 Access stratum procedure (radio access procedure)

### 1.1 Physical layer access setup and MAC setup procedures

**Purpose.** The physical layer access setup and MAC setup procedures enable the UE to establish radio access through the transmission of random access preambles and reception of random access responses, supporting power saving by allowing the UE to remain in low-power states during idle or inactive periods when no transmissions are required. These procedures are part of the transport channel setup for the Random Access Channel (RACH) and are designed to support UE power saving via DRX and dynamic resource allocation. [1]

**Network functions and interfaces.** The physical layer and MAC entity in the UE interact via transport channel configuration for the Random Access Channel (RACH), with the MAC entity receiving configuration parameters from the RRC layer and passing them to the physical layer. [2]

**Message flow.**  

**Mechanisms.** The physical layer performs a listen-before-talk procedure, where transmissions are not performed if the channel is identified as occupied, and may monitor for PUSCH trigger as specified in TS 36.213 [2], according to which transmissions are not performed if PUSCH trigger B is not received. These mechanisms allow the UE to avoid unnecessary transmissions and support power saving by reducing active radio operations. [2]  

**Key parameters and conditions.**  
- PREAMBLE_RECEIVED_TARGET_POWER: conditional; set based on UE type (BL UE, NB-IoT UE, enhanced coverage), number of repetitions, and power ramping step; may be adjusted by upper layers for enhanced coverage levels. [3]  
- PRACH transmission parameters: mandatory; include preamble format, time resources, and frequency resources for PRACH transmission. [4]  
- Root sequence index, cyclic shift, and set type: mandatory; provided to the physical layer for preamble sequence generation. [4]  

**Specifications.** Stage 2: TS 36.300 v18.8.0 (Rel-18) §5.3.0 [1], TS 38.300 v18.11.0 (Rel-18) §5.5 [5]; Stage 2: TS 36.321 v18.5.0 (Rel-18) §5.1.3 [3]; Stage 2: TS 38.213 v18.9.0 (Rel-18) §8 [4].  

**Release and implementation notes.** The configuration of enhanced coverage levels and power ramping parameters is optional and depends on upper layer configuration. The physical layer may perform open loop power control, but this depends on the physical layer solution and is not specified in detail. [1] [6]

_Check: 2 line(s) removed; unverified terms: Transmit random access preamble, Receive random access response (not found in the sources)._

### 1.2 RAN layer 2 procedures

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 36.300 v18.8.0; TS 38.300 v18.11.0; TS 36.314 v18.0.0; TS 36.322 v18.0.0; TS 36.323 v18.0.0; TS 37.324 v18.0.0; TS 38.314 v18.0.0; TS 38.322 v18.2.0; TS 38.323 v18.5.0. Search terms (suggested by the model): RRC Connection Establishment; RRC Release; RRC Reconfiguration; RRC Resume; RRC Idle Mode Entry. Note: the retrieved text does not describe this layer for the procedure.

### 1.3 RRC procedures

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 36.300 v18.8.0; TS 38.300 v18.11.0; TS 36.304 v18.5.0; TS 36.306 v18.8.0; TS 36.331 v18.11.0; TS 37.340 v18.7.0; TS 38.304 v18.6.0; TS 38.306 v18.11.0; TS 38.331 v18.11.0. Search terms (suggested by the model): RRC Release; RRC Setup; RRC Resume; RRC Inactivity Timer; RRC Connection Establishment. Note: the retrieved text does not describe this layer for the procedure.

### 1.4 RAN to core interface procedure

**Purpose.** The RAN to core interface procedure enables the UE to transition from RRC_IDLE to RRC_CONNECTED by establishing a new RRC connection and initiating NAS procedures, including the exchange of UE context data and security setup between the gNB and AMF. It facilitates the setup of radio and security parameters necessary for active communication, and supports power saving by allowing the UE to remain in low-power states when not actively communicating. [7]

**Network functions and interfaces.** The AMF (Access and Mobility Management Function) and the gNB (gNodeB) interact via the N2 NGAP interface to manage the establishment and configuration of the UE context, including security and radio parameters. [7]

**Message flow.**  
1. The gNB -> AMF: RRCSetupComplete (with first NAS message) [7]  
2. The AMF -> gNB: Initial Context Setup Request (with UE context data including PDU session context, Security Key, UE Radio Capability, and UE Security Capabilities) [8]  
3. The gNB -> AMF: Initial Context Setup Response (with UE context data and security activation confirmation) [8]  

**Mechanisms.** The procedure relies on the Initial Context Setup procedure to establish the necessary UE context at the gNB, including PDU session context and security parameters, enabling secure and functional communication. This mechanism ensures that the UE can resume active operations with the required configuration. [8] The RAN to core power saving indication is not explicitly described in the sources, but the procedure supports power saving through RRC_IDLE state management and relaxed RRM measurements when low mobility and good serving cell quality criteria are met. [6]  

**Key parameters and conditions.**  
- Initial Context Setup Request: mandatory; includes PDU session context, Security Key, UE Radio Capability, and UE Security Capabilities [8]  
- RRCSetupComplete: mandatory; carries the first NAS message from the UE [7]  

**Specifications.** Stage 2: TS 38.300 v18.11.0 (Rel-18) §9.2.1.3, §11; Stage 3: TS 38.413 v18.11.0 (Rel-18) §8.3.1.1 [7][8]  

**Release and implementation notes.** The procedure is defined for all indexed releases and allows for operator configuration of NAS procedure triggering, including per-NAS procedure basis or for all NAS procedures. The implementation of RLM and BFD relaxation is left to UE implementation when low mobility and good serving cell quality criteria are met. [6]

_Check: 1 line(s) removed; unverified terms: RRC Setup Complete (not found in the sources)._

_Search terms (suggested by the model): RAN to Core Interface Procedure; UE Power Saving Mode Control; RRC Connection Setup Request; RAN to Core Handover Procedure; RAN to Core Power Saving Indication._

### 1.5 CU-DU Split NGRAN Procedures

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 36.300 v18.8.0; TS 38.300 v18.11.0; TS 37.482 v18.1.0; TS 37.483 v18.6.0; TS 38.401 v18.7.0; TS 38.472 v18.1.0; TS 38.473 v18.11.0; TS 38.474 v18.0.0. Note: the retrieved text does not describe this layer for the procedure.

## 2 Non access stratum procedure

### 2.1 Mobility management procedure

#### 2.1.1 Access and authentication

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.501 v18.12.0 §5.10; TS 23.501 v18.12.0 §5.2; TS 23.502 v18.14.0 §4.2.9; TS 23.502 v18.14.0 §4.6; TS 23.502 v18.14.0 §4.7; TS 24.301 v18.9.0; TS 24.302 v18.7.0; TS 24.501 v18.14.0 §4.4; TS 24.501 v18.14.0 §5.4.1; TS 24.501 v18.14.0 §5.4.2; TS 24.501 v18.14.0 §5.4.3; TS 24.502 v18.8.0; TS 29.273 v18.6.0; TS 29.503 v18.13.0; TS 29.509 v18.6.0; TS 29.511 v18.3.0; TS 33.401 v18.3.0; TS 33.402 v18.1.0; TS 33.501 v18.12.0; TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0. Note: the retrieved text does not describe this layer for the procedure.

#### 2.1.2 Registration

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0; TS 23.272 v18.0.0; TS 23.316 v18.7.0; TS 23.402 v18.3.0; TS 23.501 v18.12.0 §5.3.2; TS 23.501 v18.12.0 §5.3.3; TS 23.502 v18.14.0 §4.12.2; TS 23.502 v18.14.0 §4.2.2; TS 24.301 v18.9.0; TS 24.302 v18.7.0; TS 24.501 v18.14.0 §5.5; TS 24.502 v18.8.0; TS 29.273 v18.6.0; TS 29.503 v18.13.0; TS 29.507 v18.8.0; TS 29.518 v18.15.0; TS 36.413 v18.4.0; TS 38.413 v18.11.0. Search terms (suggested by the model): Registration Procedure; Registration Request; Registration Response; Periodic Registration; Registration Update. Note: the retrieved text does not describe this layer for the procedure.

#### 2.1.3 Mobility

**Purpose.** The mobility layer in UE Power Savings Mechanisms enables the UE to manage its radio state transitions and access network selection to reduce power consumption, particularly during low mobility or when in coverage gaps, by supporting inter-system handovers and power-saving configurations such as DRX and RRM measurement relaxation. [6]

**Network functions and interfaces.** The MME and the UE interact via the N1 interface for mobility management and power saving optimization, including the exchange of unavailability period information during TAU or Attach procedures. [9]

**Message flow.**  
1. UE -> MME: TAU Request (Start of Unavailability Period, Unavailability Period Duration) [9]  
2. MME -> UE: TAU Accept (Start of Unavailability Period, Unavailability Period Duration) [9]  
3. UE -> MME: TAU Request (Start of Unavailability Period, Unavailability Period Duration) [9]  
4. MME -> UE: TAU Accept (Start of Unavailability Period, Unavailability Period Duration) [9]

**Mechanisms.** The mobility layer relies on the UE determining and notifying the network of upcoming loss of coverage via the TAU Request message, enabling the UE to remain in no service mode and avoid unnecessary radio activity. This mechanism supports power saving by allowing the UE to deactivate access stratum functions during discontinuous coverage. The layer also uses DRX configuration and RRM measurement relaxation to reduce radio measurements when the UE is in low mobility or has good serving cell quality, thereby reducing power consumption. [6]

**Key parameters and conditions.**  
- Start of Unavailability Period: conditional; included if the UE determines it will lose coverage and can predict the timing. [9]  
- Unavailability Period Duration: conditional; included if the UE determines the duration of expected coverage loss. [9]  
- TAU Request: mandatory when the UE detects an upcoming loss of coverage; may include parameters only if the UE determines them. [9]

**Specifications.** Stage 2 TS 23.401 §4.13.8.2 and Stage 2 TS 38.300 §11. [9][6]

**Release and implementation notes.** The mechanisms for enhanced discontinuous coverage and unavailability period handling are defined in Rel-18 and are subject to UE implementation in how it combines coverage gaps or manages power saving actions during unavailability. The MME may adjust timers to prevent implicit detachment during unavailability, and the UE may trigger TAU early to complete before coverage loss. [9][9]

#### 2.1.4 Event exposure

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0; TS 29.517 v18.11.0. Search terms (suggested by the model): Event Exposure Procedure; Event Exposure Message; Event Exposure Trigger; Event Exposure Indication; Event Exposure Configuration. Note: the retrieved text does not describe this layer for the procedure.

### 2.2 Session management procedures

#### 2.2.1 Control path

##### 2.2.1.1 Session setup

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0; TS 23.214 v18.0.0; TS 23.316 v18.7.0; TS 23.402 v18.3.0; TS 23.501 v18.12.0 §5.6; TS 23.502 v18.14.0 §4.3.2; TS 23.502 v18.14.0 §4.3.3; TS 23.502 v18.14.0 §4.3.4; TS 23.548 v18.10.0; TS 24.301 v18.9.0; TS 24.501 v18.14.0 §6.2.3; TS 24.501 v18.14.0 §6.3; TS 24.501 v18.14.0 §6.4; TS 24.502 v18.8.0; TS 29.274 v18.8.0; TS 29.502 v18.12.0 §5.2; TS 29.502 v18.12.0 §6.1; TS 29.503 v18.13.0; TS 29.518 v18.15.0; TS 36.413 v18.4.0; TS 38.413 v18.11.0. Note: the retrieved text does not describe this layer for the procedure.

##### 2.2.1.2 Session policy

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0; TS 23.203 v18.0.0; TS 23.501 v18.12.0 §5.14; TS 23.502 v18.14.0 §4.16.4; TS 23.502 v18.14.0 §4.16.5; TS 23.502 v18.14.0 §4.16.6; TS 23.503 v18.12.0; TS 29.212 v18.2.0; TS 29.213 v18.0.0; TS 29.214 v18.4.0; TS 29.512 v18.13.0; TS 29.513 v18.9.0; TS 29.514 v18.13.0. Note: the retrieved text does not describe this layer for the procedure.

##### 2.2.1.3 Event exposure

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 29.508 v18.11.0; TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0. Note: the retrieved text does not describe this layer for the procedure.

#### 2.2.2 Data path

##### 2.2.2.1 GTPU tunnel setup

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.214 v18.0.0; TS 23.501 v18.12.0 §5.8; TS 23.502 v18.14.0 §4.3.2; TS 23.502 v18.14.0 §4.4.1; TS 29.244 v18.10.0; TS 29.274 v18.8.0; TS 29.281 v18.4.0; TS 36.413 v18.4.0; TS 36.414 v18.0.0; TS 36.424 v18.0.0; TS 36.425 v18.0.0; TS 38.414 v18.0.0; TS 38.415 v18.2.0; TS 38.424 v18.0.0; TS 38.425 v18.1.0; TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0. Note: the retrieved text does not describe this layer for the procedure.

##### 2.2.2.2 QoS

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.203 v18.0.0; TS 23.501 v18.12.0 §5.7; TS 23.502 v18.14.0 §4.14.1; TS 23.502 v18.14.0 §4.3.3; TS 23.503 v18.12.0; TS 24.301 v18.9.0; TS 24.501 v18.14.0 §6.2.5; TS 29.212 v18.2.0; TS 29.213 v18.0.0; TS 29.244 v18.10.0; TS 29.274 v18.8.0; TS 29.512 v18.13.0; TS 29.513 v18.9.0; TS 37.324 v18.0.0; TS 38.300 v18.11.0; TS 38.415 v18.2.0; TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0. Note: the retrieved text does not describe this layer for the procedure.

##### 2.2.2.3 Policy enforcement

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 23.203 v18.0.0; TS 23.214 v18.0.0; TS 23.501 v18.12.0 §5.14; TS 23.501 v18.12.0 §5.8.2; TS 23.502 v18.14.0 §4.16.5; TS 23.502 v18.14.0 §4.4.2; TS 23.503 v18.12.0; TS 23.548 v18.10.0; TS 29.212 v18.2.0; TS 29.244 v18.10.0; TS 29.512 v18.13.0; TS 29.513 v18.9.0; TS 23.007 v18.5.0; TS 23.401 v18.8.0; TS 23.527 v18.6.0. Note: the retrieved text does not describe this layer for the procedure.

### 2.3 5G core network service interfaces

_Not found in the retrieved text._ This layer takes part in every system procedure, so the mapped clauses or the layer hints probably do not reach the text that describes it.

Searched: TS 29.500 v18.10.0; TS 29.501 v18.7.0; TS 29.504 v18.13.0; TS 29.510 v18.11.0; TS 29.520 v18.15.0; TS 29.522 v18.13.0. Note: the retrieved text does not describe this layer for the procedure.

## 3 Service layer procedure

### 3.1 Ims service layer procedures

**Not applicable, according to the indexed specifications.** The sources do not describe any interaction between the "ims service layer procedures" layer and UE power savings mechanisms; instead, they discuss PLMN change procedures, SIP signalling, NAT traversal, and security mechanisms, none of which relate to power saving functions.

Searched: TS 23.167 v18.2.0; TS 23.216 v18.0.0; TS 23.218 v18.0.0; TS 23.221 v18.0.0; TS 23.228 v18.12.0; TS 23.292 v18.0.0; TS 23.501 v18.12.0 §5.16.3; TS 23.501 v18.12.0 §5.16.4; TS 23.502 v18.14.0 §4.13.4; TS 23.502 v18.14.0 §4.13.6; TS 24.229 v18.11.0; TS 24.292 v18.0.0; TS 26.114 v18.13.0; TS 29.214 v18.4.0; TS 29.514 v18.13.0.

### 3.2 Location procedures

**Not applicable, according to the indexed specifications.** The sources describe location procedures, event reporting, and UE positioning capabilities, but none mention or relate to UE power savings mechanisms, including any power-saving functions or triggers within the service layer procedures.

Searched: TS 23.167 v18.2.0; TS 23.271 v18.0.0; TS 23.273 v18.12.0; TS 36.455 v18.1.0; TS 37.355 v18.8.0; TS 38.455 v18.9.0.

## 4 Operations and management layer procedures

**Not applicable, according to the indexed specifications.** The sources do not describe any role for the operations and management layer procedures in UE power savings mechanisms; instead, they refer to monitoring and measurement functions related to MIMO coverage, power saving mechanisms, and OAM performance observability, which are not tied to the operations and management layer procedures.

Searched: TS 23.501 v18.12.0 §5.25; TS 28.313 v18.2.0; TS 28.541 v18.15.0; TS 28.550 v18.6.0; TS 28.552 v18.12.0; TS 28.554 v18.9.0; TS 32.401 v18.0.0; TS 32.404 v18.3.0; TS 32.432 v18.0.0; TS 32.436 v18.0.0; TS 32.522 v11.7.0; TS 36.314 v18.0.0; TS 38.314 v18.0.0.

## 5 Charging procedures

**Not applicable, according to the indexed specifications.** The sources describe charging procedures related to session and event-based charging, quota management, and notifications, but do not mention any connection to UE power savings mechanisms or power-saving functions for user equipment.

Searched: TS 23.203 v18.0.0; TS 23.501 v18.12.0 §5.12; TS 23.502 v18.14.0 §4.16.8; TS 23.502 v18.14.0 §4.4.4; TS 23.503 v18.12.0; TS 29.244 v18.10.0; TS 32.240 v18.9.0; TS 32.291 v18.13.0; TS 32.298 v18.10.0; TS 32.299 v18.0.0.

## 6 Legal intercept procedures

**Not applicable, according to the indexed specifications.** no text in the mapped specifications relates this layer to the procedure (nearest distance 1.06)

Searched: TS 23.501 v18.12.0 §5.2.7.

## Sources

[1] TS 36.300 v18.8.0 (Rel-18) §5.3.0 Transport channel types, step 1,2,3,4  
[2] TS 36.321 v18.5.0 (Rel-18) §4.2.1 MAC Entities  
[3] TS 36.321 v18.5.0 (Rel-18) §5.1.3 Random Access Preamble transmission  
[4] TS 38.213 v18.9.0 (Rel-18) §8 Random access procedure  
[5] TS 38.300 v18.11.0 (Rel-18) §5.5 Transport Channels, step 1,2,3  
[6] TS 38.300 v18.11.0 (Rel-18) §11 UE Power Saving  
[7] TS 38.300 v18.11.0 (Rel-18) §9.2.1.3 State Transitions, step 1,3,6,9,2  
[8] TS 38.413 v18.11.0 (Rel-18) §8.3.1.1 General  
[9] TS 23.401 v18.8.0 (Rel-18) §4.13.8.2 Mobility Management and UE Power Saving Optimization

## Run statistics

**Total run time:** 4 min 35 s (275.4 s)  
**Total tokens:** 655,585 (650,987 input, 4,598 output)

| Stage | Calls | Input tokens | Output tokens | Time (s) |
|---|---:|---:|---:|---:|
| Embedding | 47 | 1,061 | 0 | 0.6 |
| LLM: search-term expansion | 21 | 3,295 | 152 | 29.8 |
| Reranking | 58 | 541,245 | 0 | 40.0 |
| LLM: relevance judge | 16 | 63,489 | 32 | 50.9 |
| LLM: section writer | 6 | 29,383 | 4,206 | 79.6 |
| LLM: applicability | 4 | 12,514 | 208 | 15.2 |
| **Total** | **152** | **650,987** | **4,598** | **216.1** |

_Input tokens: prompts sent to the LLM, texts embedded, query-passage pairs reranked. Output tokens: text generated by the LLM. Stage time is time spent in that model; the rest of the run time is loading models, searching the index and the checks._
