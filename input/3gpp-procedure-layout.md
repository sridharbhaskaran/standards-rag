# 3gpp Procedure Layout

> One layer per line, nested by indentation. Layers marked [selective] (and the layers under them)
> are not part of every system procedure; explanations state whether they apply to the procedure.

system procedure
  - access stratum procedure (radio access procedure)
    - physical layer access setup and MAC setup procedures
    - RAN layer 2 procedures
    - RRC procedures
    - RAN to core interface procedure
    - CU-DU Split NGRAN Procedures
  - non access stratum procedure
    - mobility management procedure
      - access and authentication
      - registration
      - mobility
      - event exposure
    - session management procedures
      - control path
        - session setup
        - session policy
        - event exposure
      - data path
        - GTPU tunnel setup
        - QoS
        - policy enforcement
    - 5G core network service interfaces
  - service layer procedure [selective]
    - ims service layer procedures
    - Location procedures
  - operations and management layer procedures [selective]
  - charging procedures [selective]
  - legal intercept procedures [selective]
