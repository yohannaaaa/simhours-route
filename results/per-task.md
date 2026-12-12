| Config | Task | Result | Tests | Requests A/B | Tokens in / cache-read / out | Switches | Reference cost | Same tokens all on A | Notes |
|---|---|---|---|---|---|---|---|---|---|
| A | copier-org__copier-2646 | not solved | 1 failed, 6 passed | 18/0 | 114,714/283,019/8,796 | 0 | $0.0649 | $0.0649 | stopped by provider error (429) = quota-limited |
| A | nesquena__hermes-webui-330_interface | not solved | 4 failed, 4 passed | 40/0 | 166,522/1,399,261/10,903 | 0 | $0.1192 | $0.1192 | hit turn cap |
| A | pyinfra-dev__pyinfra-1679_interface | solved | 13 passed | 30/0 | 175,178/604,592/35,977 | 0 | $0.1606 | $0.1606 | solved; the run then ended on a provider error (429,503) |
| A | olofk__fusesoc-776_interface | not solved | 1 failed, 14 passed | 29/0 | 77,426/389,045/15,169 | 0 | $0.0728 | $0.0728 | stopped by provider error (429) = quota-limited |
| A | sigma67__ytmusicapi-909_interface | infra failure (before any model call) |  |  |  |  |  |  | stderr: None |
| B | copier-org__copier-2646 | not solved | 1 failed, 6 passed | 0/6 | 10,649/14,784/553 | 0 | $0.0004 | $0.0050 | hit turn cap |
| B | nesquena__hermes-webui-330_interface | not solved | 4 failed, 4 passed | 0/6 | 26,900/59,136/594 | 0 | $0.0012 | $0.0113 | hit turn cap |
| B | pyinfra-dev__pyinfra-1679_interface | not solved | 3 failed, 10 passed | 0/6 | 14,881/14,784/930 | 0 | $0.0005 | $0.0072 | hit turn cap |
| B | olofk__fusesoc-776_interface | not solved | 1 failed, 14 passed | 0/6 | 18,997/12,672/555 | 0 | $0.0006 | $0.0075 | hit turn cap |
| B | sigma67__ytmusicapi-909_interface | not solved | 1 error | 0/6 | 16,182/21,120/849 | 0 | $0.0006 | $0.0076 | hit turn cap |
| Best | copier-org__copier-2646 | not solved | 1 failed, 6 passed | 37/3 | 120,293/698,090/8,402 | 1 | $0.0763 | $0.0780 | hit turn cap |
| Best | nesquena__hermes-webui-330_interface | not solved | 4 failed, 4 passed | 37/3 | 188,344/533,392/5,053 | 1 | $0.0836 | $0.0851 | 9 provider errors (503), retried by Pi; hit turn cap |
| Best | pyinfra-dev__pyinfra-1679_interface | not solved | 3 failed, 10 passed | 15/3 | 84,566/128,219/10,963 | 1 | $0.0513 | $0.0566 | Harbor agent timeout (50 min) on a slow network; numbers rebuilt from the trace |
| Best | olofk__fusesoc-776_interface | not solved | 1 failed, 14 passed | 10/3 | 56,507/69,352/1,509 | 1 | $0.0186 | $0.0228 | 1 provider errors (503), retried by Pi; Harbor agent timeout (50 min) on a slow network; numbers rebuilt from the trace |
| Best | sigma67__ytmusicapi-909_interface | not solved | 1 error | 37/3 | 162,193/1,307,363/1,750 | 1 | $0.0884 | $0.0923 | 2 provider errors (503), retried by Pi; hit turn cap |
