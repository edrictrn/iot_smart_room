---
papersize: a4
geometry: [top=24mm, bottom=23mm, left=27mm, right=25mm]
fontsize: 11pt
mainfont: Times New Roman
colorlinks: true
linkcolor: black
urlcolor: blue
header-includes:
  - |
    \renewcommand{\thefigure}{2.\arabic{figure}}
---

**VIETNAM NATIONAL UNIVERSITY – HO CHI MINH CITY**  
**HO CHI MINH CITY UNIVERSITY OF TECHNOLOGY**  
**FACULTY OF COMPUTER SCIENCE AND ENGINEERING**

# COURSE PROJECT REPORT {.unlisted .unnumbered}

**COURSE: INTERNET OF THINGS (IoT)**

**SMART ROOM MONITORING & AUTOMATION**

Instructor: Dr. Nguyễn Hòa Hưng  
Class: [ClassCode]   Group: [GroupCode]  
Semester 261, Academic Year 2026–2027

| No. | Full name | Student ID | HCMUT email |
|:---|:---|:---|:---|
| 1 | [Complete] | [Complete] | [Complete] |
| 2 | [If applicable] | [Complete] | [Complete] |
| 3 | [If applicable] | [Complete] | [Complete] |

Ho Chi Minh City, [submission date]

**Integration checkpoint, 5 December 2026.** DHT20 has produced valid measurements in the main room firmware, and the Mac has read the same physical board through its LAN API and gateway. Final wiring, LCD detection, LDR response, PIR transitions and physical MANUAL LED behavior have now been checked. CoreIOT telemetry, remote control, a real heat alarm/Web notification, gateway anomaly inference and OTA 1.2.0 to 1.2.1 have now run. Team metadata, hardware photographs, video/repository links and direct device-browser control remain pending; this is a verified implementation checkpoint, not a final submission.

\newpage

# Submission information {.unlisted .unnumbered}

| Item | Information |
|:---|:---|
| GitHub repository | [Add verified link and grant lecturer access if private] |
| Demo video | [Add link after recording the full hardware demonstration] |
| CoreIOT dashboard | https://app.coreiot.io/dashboards/ed425c50-f05d-11f1-8f3c-9d5fb269b645 (tenant sign-in/access required) |
| Submission date | [dd/mm/yyyy] |

## Task assignment table

The roles below are proposed. Replace them with actual contributions and percentages totaling 100%.

| Member | Responsibility | Share |
|:---|:---|:---|
| [Name / ID] | Wiring and firmware, AUTO/MANUAL and ESP32 web (T07) | [ ]% |
| [Name / ID] | Python Gateway, local UI, data collection and measurements (T08, T10, T09 if validated) | [ ]% |
| [Name / ID] | CoreIOT, alarm notifications, release and report (T11–T14 as applicable) | [ ]% |

## Technology element self-assessment table

| Code | Maximum points | Current implementation and evidence |
|---|---:|---|
| T01 | 0.5 | Unclaimed: Arduino I2C is not Tasmota. |
| T02 | 1.0 | Not implemented: no RS485 sensor. |
| T03 | 1.5 | Not implemented: no BLE sensor. |
| T04 | 1.0 | Not implemented: no on-device TinyML. |
| T05 | 1.0 | Not implemented: gateway training tools do not establish TinyML export. |
| T06 | 1.5 | Not implemented: LAN uses Wi-Fi HTTP. |
| T07 | 1.0 | Partial: actual device API works; direct browser display/control evidence pending. |
| T08 | 1.0 | Verified: real board telemetry stored by CoreIOT; five dashboard RPCs acknowledged. |
| T09 | 1.0 | Statistical anomaly baseline trained/evaluated on real data; live inference stored in CoreIOT. T09 eligibility subject to lecturer review. |
| T10 | 1.0 | Real gateway UI and control tested; physical D13 confirmed by user; video pending. |
| T11 | 1.0 | Verified: separate Smart Room dashboard from existing template and remote RPC. |
| T12 | 1.0 | Verified: dedicated profile RuleChain creates and clears a real temperature alarm. |
| T13 | 0.5 | Verified: real DHT20 crossing and Web notification at 10:57, 5 Dec. 2026. |
| T14 | 2.0 | Verified: USB bootstrap 1.2.0, then CoreIOT/network OTA to 1.2.1; cloud UPDATED. |
| T15 | 2.0 | Unclaimed: direct Device API uploads are not cloud Gateway synchronization. |

These are maximum rubric weights, not awarded points. Core targets T07, T08, T10, T11, T12 and T13 total 5.5 if demonstrated with evidence. T08/T10/T11/T12/T13/T14 now have real functional evidence (maximum combined weight 6.5); T09 adds up to 1.0 if the statistical model meets course expectations. T07 still lacks direct browser evidence. No advanced N01-N07 item is claimed; N06 requires a separate verified demonstration of detecting and recording real events. Full per-code status is maintained in `SELF_ASSESSMENT.md`.

Source: official Course Project Announcement, 27 October 2026, pp. 2-3. Final grade is determined by the lecturer. The report, GitHub source and a 5-10 minute demonstration video remain required.

\newpage

# Contents {.unlisted .unnumbered}

1. Introduction  
2. System analysis  
3. System implementation  
4. System measurement and testing  
5. Conclusion and future work  
6. Source code user guide  
7. References  
8. Appendix

## Abbreviations

| Term | Meaning |
|:---|:---|
| ADC | Analog-to-digital converter |
| GPIO | General-purpose input/output |
| LAN | Local area network |
| LDR | Light-dependent resistor |
| OTA | Over-the-air firmware update |
| PIR | Passive infrared motion sensor |
| RPC | Remote procedure call |

# CHAPTER 1. INTRODUCTION

## 1.1 Problem and users

**What.** A small room needs environmental monitoring and convenient lighting control. The project prototype measures temperature, relative humidity and light, and uses motion detections to control a demonstration LED.

**Why.** A person in the room needs an immediate lighting response. A remote user needs both environmental trends and the device's confirmed output state. A temporary cloud outage should leave motion-based lighting operational.

**Who and when.** Occupants use the room LED and local interface during normal use. A remote operator checks the dashboard, changes the lighting mode and receives a notification when a valid temperature sample crosses the configured threshold.

**How.** One ESP32-S3 YoloUNO performs sensing and controls the light [1]. A Python PC Gateway collects observations, forwards remote commands and reports confirmed states to CoreIOT [2], [3].

## 1.2 Related solutions

| Solution | Capability | Design choice in this project |
|:------------------------|:-----------------------------|:----------------------------------------------|
| CoreIOT device dashboard and RPC [2], [3] | Remote device telemetry and control | The dashboard presents confirmed state. Lighting timing is executed on the ESP32. |
| ThingsBoard REST gateway connector [4] | Polling devices and forwarding platform RPC | A Python gateway adds a local room view, SQLite logs and sample export. |
| ESP32 local web interface [1], [5] | On-device browser access over Wi-Fi | A shared control routine handles local and forwarded commands using the same mode rules. |

## 1.3 Objectives and scope

The prototype targets a five-second sampling interval, a thirty-second LED hold after the latest detected motion, and a cloud control acknowledgment within five seconds under lab network conditions. Table 4.1 lists acceptance targets. Testing covers one low-voltage YoloUNO and a Mac running the Python gateway. This design assumes the course accepts the board and PC as the participating devices. ADC values are relative light measurements. The remote data source reflects the latest observed device state after reconnect. Historical delivery of every offline sample is outside the design scope.

## 1.4 Proposed features

| ID | Feature and observable behavior | Priority |
|:------|:------------------------------------------------------------------------|:---------|
| F01 | The YoloUNO reads temperature, humidity and LDR approximately every five seconds. The room node observes PIR between samples. | Required |
| F02 | Motion in AUTO turns on the LED. Continued detection extends the hold period. | Required |
| F03 | Gateway and CoreIOT show node state, recent values and connectivity. | Required |
| F04 | A dashboard user selects mode and controls the LED in MANUAL. Successful response follows device acknowledgment. | Required |
| F05 | Production scripts use >35 °C to trigger and ≤33 °C to clear. The active demo uses >28 °C and ≤27.5 °C, with real measurements. | Required |
| F06 | The ESP32 serves its own monitoring and control page on the LAN. | Required |
| F07 | The PC Gateway serves a local view with command results, node status and event history. | Required |
| F08 | Gateway detects unusual sensor readings using a baseline trained on real normal sessions. | Optional |
| F09 | An assigned CoreIOT package changes a node firmware version after payload verification. | Stretch |

# CHAPTER 2. SYSTEM ANALYSIS

## 2.1 Overall architecture

![Telemetry, command and state acknowledgment paths.](architecture.png){width=92%}

The YoloUNO and Mac connect to the same lab Wi-Fi. The Mac polls the node API over LAN HTTP. The gateway uses one CoreIOT device token to send HTTPS telemetry. The gateway keeps a long poll for server-side RPC [3]. When a command arrives, it forwards the command to the YoloUNO; the response carries the device's observed mode and LED state.

## 2.2 Functional decomposition and layers

| Layer | Responsibility and choice |
|:-----------------|:------------------------------------------------------------------|
| Sensor and actuator | DHT20 for temperature and humidity, LDR to ADC for relative light [6], [7], PIR input and digital LED for room. |
| Node logic | Firmware samples environmental inputs and evaluates AUTO locally. A single validated command path handles both interfaces. |
| LAN | Wi-Fi plus HTTP carries JSON state and commands. Basic authentication limits node API access on the project LAN. |
| Gateway | Polls nodes, records events and distinct observations in SQLite [8], forwards RPC and exposes a PC dashboard. |
| CoreIOT | One device profile and one dashboard alias group telemetry, alerts and remote control. |
| AI extension | A node-specific normal baseline scores deviations in temperature, humidity and light. |

## 2.3 Mapping of features to technology elements

| Feature | Grading code | Implementation |
|:----------|:------------------|:-------------------------------------------------------------|
| F01, F02 | Supporting functions | GPIO, ADC and local firmware provide input and output for graded functions. |
| F03, F04 | T08, T11 | Python Gateway and CoreIOT acquire, display and control node state. |
| F05 | T12, T13 | RuleChain validation, threshold with hysteresis and alarm notification. |
| F06 | T07 | Device-hosted HTML and command/state API. |
| F07 | T08, T10 | PC-hosted gateway dashboard and event log. |
| F08 | T09 | Trained baseline and anomaly telemetry on gateway. |
| F09 | T14 | CoreIOT package assignment and verified device firmware update. |

The Arduino DHT20 and LDR paths provide sensing for the application. T01 specifically requires Tasmota; this firmware does not claim it. Ordinary HTTP Device API uploads do not claim cloud Gateway synchronization T15. The T01, T02 and T03 sensor points require their specified interfaces and are unclaimed.

## 2.4 Hardware and non-rubric technologies

| Item | Qty. | Function |
|:---|---:|:---|
| YoloUNO (ESP32-S3) | 1 | Room sensing and light control |
| DHT20 | 1 | Temperature and humidity on I2C1 |
| LCD1602 | 1 | Local temperature/humidity and lighting state on I2C2 |
| LDR module or divider | 1 | Relative light level |
| PIR module | 1 | Room motion |
| LED and 330 Ω series resistor | 1 | Room light indicator if no discrete LED is suitable |
| PC and 2.4 GHz Wi-Fi | 1 each | Supervisor gateway and local network |

SQLite stores testable command events and one record per node, boot ID and sample sequence [8]. HTTPS provides the platform transport and device access tokens scope it per node [2], [3]. The LAN URL, Wi-Fi settings and GPIO mapping remain configuration values.

# CHAPTER 3. SYSTEM IMPLEMENTATION

## 3.1 Hardware and wiring

The final wiring uses DHT20 on red I2C1 and LCD1602 on red I2C2, sharing SDA GPIO11 and SCL GPIO12. PIR uses the D5-D6 Grove port (D5/GPIO8), and LDR uses A0-A1 (A0/GPIO1). The onboard D13 LED at GPIO48 is the demonstration room light; the separate RGB LED is at GPIO45. The user confirmed moving PIR and LDR out of I2C3/I2C4 on 5 December 2026. ADC readings captured before that move are not treated as light measurements.

The firmware detected the LCD at address 0x21 after the final wiring change. Serial then recorded DHT20 valid=1, LDR ADC values around 3700 and PIR activity followed by LED state=1 mode=AUTO. The user saw P change from 0 to 1 on the LCD and confirmed physical D13 operation in MANUAL. A labeled photograph and video remain pending.

## 3.2 Firmware and on-device interface (T07)

The room firmware enables environmental sensing, motion detection and LED control on one board. A DHT checksum failure sets `dhtValid=false`. The node API returns null for unavailable temperature and humidity. Sample and boot identifiers distinguish a new reading from a status refresh or a restart.

On startup the room LED is off. After the configurable warm-up, PIR detections refresh the hold interval. AUTO switches the LED based on the current motion latch. MANUAL preserves the last command and continues observing PIR for monitoring. A manual LED command received in AUTO returns a rejection. The node web client shows the confirmed mode and output.

## 3.3 Gateway and local monitoring (T08, T10)

The gateway polls the YoloUNO in a worker thread. A command acquires the same per-device lock used for polling, and its response refreshes the gateway snapshot. The gateway retains known data while marking a stale node offline. Fresh reads restore the live flag. Events and samples persist in SQLite. The PC interface displays the connection flag, sample validity and device-confirmed state and exports eligible samples to CSV.

## 3.4 CoreIOT dashboard and RuleChain (T11–T13)

Create one CoreIOT device under the Smart Room Node profile. Configure its dashboard alias and charts, then add two-way RPC buttons on that alias. The RuleChain first accepts valid node status and sensible measurements. It raises `ROOM_HIGH_TEMPERATURE` above 35 °C and clears it at or below 33 °C. The notification is attached to the **Created** transition to avoid sending on each repeated hot sample.

The tenant has SmartRoom-room under Smart Room Node and an active dedicated chain Smart Room Processing - Demo 28C. Active demo thresholds are >28 °C and ≤27.5 °C. The repository retains the 35/33 °C production scripts separately. Dashboard RPC, alarm creation/clearing and Web notification were observed on the real tenant; see §4.6.

## 3.5 Gateway anomaly detection (T09)

The training tool learns means and sample deviations from normal sessions. It uses a scale floor per input and selects a score threshold from a separate normal validation session. The score is the maximum absolute normalized feature deviation. Assess precision, recall, F1 and the confusion matrix on a held-out session whose labels come from the experimental scenario. When enabled with a trained model, the gateway publishes the score and flag on valid measurements.

The statistical model has been trained and evaluated on separate real observations, then enabled on the live Mac Gateway. Cloud telemetry includes anomalyScore, anomaly, anomalyThreshold and anomalyModel. See §4.7 for counts, results and limits.

## 3.6 OTA firmware update (T14)

The optional gateway worker polls assigned package metadata. It downloads the selected binary from the platform's HTTPS Device API, verifies SHA-256, and forwards it to the corresponding LAN node. The node recomputes the hash while writing the inactive partition. A verified image can be selected for restart. The gateway uses the reported version after boot to mark the update complete [9].

The tenant delivered a real secret-free 1.2.1 image over HTTPS to the gateway and Wi-Fi to the YoloUNO. USB bootstrap 1.2.0 provisioned the existing Wi-Fi/LAN credentials in NVS. Version, bootId, valid sensors and control were checked after OTA; see §4.8.

# CHAPTER 4. SYSTEM MEASUREMENT AND TESTING

## 4.1 Test design

Test with the YoloUNO powered, record its distance from the access point, and record the connection paths of the Mac and CoreIOT. Use repeated runs. For each hardware measurement, record the count, mean, minimum and maximum. For alarm tests, establish readings below the clear threshold, cross the trigger threshold, hold, then return below the clear threshold.

## 4.2 Software verification

| Check | Observed result |
|:---|:---|
| Firmware compile, room | Passed: latest secret-free 1.2.1 uses 1,071,857 bytes program flash and 48,976 bytes static RAM. OTA payload size is 1,092,144 bytes including image structure. LCD/DHT20 and controls continued after OTA. |
| Gateway logic with test doubles | Seven checks passed, covering AI transition/invalid-input handling, OTA status identity, state collection, deduplication, RPC acknowledgment, rejection, connection status recovery and OTA checksum checks. |
| RuleChain scripts | Fourteen filter assertions passed with local payloads; this does not verify a tenant RuleChain. |
| Hardware measurements and CoreIOT delivery | Real DHT20/PIR/LDR/LCD, gateway control, cloud telemetry/RPC, heat alarm, AI inference and OTA verified; direct board browser and full video pending. |

## 4.3 Hardware targets and measurement evidence

Table 4.1. Acceptance targets for hardware testing.

| Metric | Proposed target | Evidence to add |
|:--------------------------------|:-----------------------------|:----------------------------------|
| Environmental sample interval | Approximately 5 s | Serial timestamps for consecutive samples |
| PIR signal to LED output | At most 300 ms after active PIR signal | One clock for both transitions |
| Hold after last detected motion | Approximately 30 s | Last active observation and LED-off timestamp |
| Local gateway command to ACK | At most 2 s | Gateway event and video frame of device output |
| CoreIOT command to ACK | At most 5 s | Dashboard request and gateway/device ACK |
| Sensor to CoreIOT display | At most 8 s | Synchronized screen or instrument capture |
| Hot sample to Web notification | At most 10 s | Alarm and notification timestamps |
| Rejoin LAN to live indication | At most 15 s | Router/device reconnect and gateway recovery |
| OTA assignment to verified running version | Record if available | CoreIOT assignment, checksum, boot log |
| Model test quality | Report on held-out sessions | Test metrics and confusion matrix |

## 4.4 Actual DHT20 and gateway observations (5 December 2026)

The main room firmware produced 13 consecutive valid DHT20 samples, sequences 5-17, received from 03:11:04.473 to 03:12:04.473 UTC (10:11-10:12 in Vietnam). Temperature ranged from 28.43 to 28.48 °C and humidity from 44.58 to 47.17 %RH. The 12 host-observed sample intervals averaged 5000 ms, with minimum 4998 ms and maximum 5002 ms. These timestamps measure Serial receipt on the Mac, including USB and host scheduling; they are not calibrated sensor timing or accuracy measurements.

The Mac subsequently read `nodeId=room`, `dhtValid=true` and a matching `bootId` through both the YoloUNO API and the running Python Gateway. Gateway UI commands returned real device acknowledgments, including MANUAL at 38.6 ms and LED-on at 97.7 ms in the observed run. A later MANUAL run had four LED-command ACK timeouts and an AUTO-command ACK timeout, despite the user observing the intended physical LED changes. Those errors remain in the original run evidence; a separate retest is stored independently. The user confirmed that D13 physically switched on for five seconds and off for five seconds twice in MANUAL. This visual confirmation is recorded separately from ACK success. Further controlled repetitions and video are still needed for final latency claims.

![Observed DHT20 temperature and humidity from 13 real samples; axes show the measured range, not sensor accuracy.](dht20-observed.png){width=95%}

Raw evidence: `evidence/room-serial.log`, `evidence/room-serial-samples.csv`, `evidence/live-api-before-rewire.json`, gateway SQLite events and `measurements.csv`. The pre-rewire ADC readings do not establish LDR behavior. No cloud receipt, alarm notification, physical photograph or video is fabricated or inferred from a local test.

## 4.5 Final wiring checks and AUTO hold

After moving LDR to A0/GPIO1, the user explicitly reported covering the sensor. Two captured readings were 1993 and 1974 ADC. After the user explicitly confirmed uncovering it, the captured readings were 3658, 3643 and 3635 ADC. These values verify an electrical response to the user's action under the room conditions; they do not establish an illuminance calibration or repeatability across lighting conditions.

With PIR on D5/GPIO8, Serial recorded ready=1, active=1 and LED state=1 mode=AUTO. In a later quiet interval, PIR became inactive at 03:32:58.335 UTC and AUTO switched the LED off at 03:33:28.333 UTC: a single host-observed hold interval of 29,998 ms. This supports the configured 30-second hold; it is one trial, not a ten-trial latency study. LCD acknowledged at 0x21, and the user observed P changing on the physical display. Physical D13 on/off operation was confirmed by the user in MANUAL.

Evidence: `evidence/room-auto-hold.log`, `evidence/room-final-serial.log`, `evidence/ldr-covered.json`, `evidence/ldr-uncovered.json`, and `evidence/manual-real-acks.json`. Cloud telemetry, RPC, alarm and notification were later verified in §4.6.

## 4.6 CoreIOT telemetry, RPC and real heat alarm

The private Smart Room dashboard stores real node data and forwards confirmed commands. After the USB logging fix in firmware 1.1.1, 22/22 local gateway commands succeeded with Serial closed and no retries: mean gateway-to-board ACK 105.9 ms, range 38.8-293.9 ms. Five subsequent dashboard RPCs also succeeded. Their gateway-to-board ACK times were 43.7, 130.2, 44.0, 108.5 and 148.6 ms; these exclude cloud routing and browser time, so they are not end-to-end RPC latency measurements. Historical failed commands remain in the original logs.

The user warmed the actual DHT20 by cupping hands around it. A gateway sample at 10:56:59.913 Vietnam time measured 28.1 °C; readings later reached 30.1 °C. CoreIOT created ROOM_HIGH_TEMPERATURE and delivered a Web notification at 10:57:00 on 5 December 2026. Once the sensor cooled, the platform showed Cleared, unacknowledged. The active demo triggers above 28 °C and clears at or below 27.5 °C; this is distinct from the production 35/33 °C scripts. UI timestamps have second resolution and clocks were not synchronized for an exact alert-latency claim.

![Actual Smart Room cloud dashboard, captured from the signed-in tenant.](evidence/coreiot-dashboard.jpg){width=95%}

![Actual CoreIOT Web notification for the real DHT20 heat alarm. Historical rule-configuration error notifications remain in the inbox.](evidence/coreiot-notification.jpg){width=95%}

The first imported draft alarm node used two unsupported configuration fields. The corrected dedicated chain uses the tenant-compatible schema and is assigned only to the Smart Room profile. The unused draft and historical failures are not treated as successful runs. Existing LAB1 resources and the Root Rule Chain were preserved.

## 4.7 Real gateway anomaly model and live inference

The normal-data model learns per-feature means/scales from 30 real rows, then selects a threshold from 20 separate normal validation rows. The maximum absolute normalized deviation is compared with threshold 4.885427. A chronological held-out test contains nine normal and nine user-confirmed covered-LDR observations: TP=9, TN=9, FP=0, FN=0; precision, recall, F1 and accuracy are 1.0 for these 18 observations only. Data and labels are retained in evidence/ai-labeled-real.csv with provenance. Test observations were not used to select the threshold or retrain the model.

This is a simple one-class statistical anomaly model, not TinyML or a neural network. All data came from one room and nearby time windows. Labels represent the instructed cover/uncover condition, not all possible equipment faults; no cross-room or multi-day accuracy is claimed. T09 credit depends on the lecturer accepting this model as AI under the rubric.

In a second live test that was not used for training, gateway events recorded anomaly=true with score 86.534 at 11:14:10.819 and returned false/1.153 at 11:14:56.296 after uncovering. CoreIOT visibly stored anomaly=true, model name, score 87.889 and the threshold at 11:14:31. The local gateway now displays the result and records state transitions, while invalid DHT data suppress inference. Times here are Vietnam local time; raw event JSON uses UTC.

![Actual cloud inference during the second LDR-cover test, with new firmware 1.2.1 already running. The INITIATED field is historical status before the status-message fix described below.](evidence/ai-cloud.jpg){width=95%}

## 4.8 Real OTA 1.2.0 to 1.2.1

A USB-provisioned bootstrap 1.2.0 enabled authenticated OTA and stored connection settings in Preferences/NVS. The subsequent 1.2.1 OTA image contains empty configured credential constants and reuses the board's NVS. The build tool restores private configuration after building and scans the binary for configured secrets. NVS is not encrypted, and SHA-256 provides integrity checking rather than a firmware signature.

The 1,092,144-byte package was uploaded to CoreIOT and assigned only to SmartRoom-room. SHA-256 is db5b461af9b2d3c25d3ca746e60e5c2913ee17dbf50ebd50d255ad79af5ab8c5. Gateway events on 5 December recorded DOWNLOADING at 11:13:37.891, VERIFIED at 11:13:39.007, UPDATING at 11:13:47.297, and actual version confirmation UPDATED at 11:14:17.730. This single observed download-to-version interval was 39.839 seconds, including the periodic 30-second observation schedule; it is not pure flash time or cloud-assignment latency.

The bootId changed from 3297114251 to 962242726 and firmware reported 1.2.1 with dhtValid=true. Four post-OTA commands (MANUAL, LED on, LED off, AUTO) all returned device ACKs. The final state is AUTO. USB remained connected for power; the target image was transferred through CoreIOT HTTPS and LAN Wi-Fi, without a USB upload of 1.2.1.

Initially, isolated OTA status messages lacked the room identity/health fields and were rejected by the room telemetry filter. The gateway was corrected to include validated identity and observations; CoreIOT then visibly stored fw_state=UPDATED and current_fw_version=1.2.1 at 11:16:33. Original events and the repaired cloud confirmation are kept separately.

![Actual CoreIOT UPDATED status and current firmware 1.2.1 after the status-message fix.](evidence/ota-cloud.jpg){width=95%}

# CHAPTER 5. CONCLUSION AND FUTURE WORK

The project design assigns time-sensitive lighting to the ESP32 and monitoring and remote routing to the PC Gateway. The single-board DHT20 firmware compiles and has run on the board. The gateway has read valid DHT20 values from that same real node. CoreIOT remote control, a real temperature alert, statistical anomaly inference and OTA have also run. Complete the direct board-browser demonstration, hardware photographs, video, group metadata and repository links before submission. Repeat timing and AI measurements across more conditions before generalizing results.

The prototype uses relative ADC values, one LAN and a low-voltage demonstration LED. Hardware behavior depends on the selected sensor and its warm-up interval. Further work can add sensor calibration, persistent offline history and authenticated transport on the local network.

# CHAPTER 6. SOURCE CODE USER GUIDE

## 6.1 Repository and components

| Folder | Contents |
|:---|:---|
| `firmware/` | Single-board ESP32 firmware and example configuration |
| `gateway/` | Python HTTP bridge, device states, SQLite and local UI |
| `coreiot/` | Device/profile/dashboard setup and RuleChain scripts |
| `ai/` | Training and evaluation CLI |
| `docs/`, `tools/` | Evidence workflow, measurement sheet and software checks |

## 6.2 Reproduce and validate

1. Install PlatformIO with Espressif32 8.0.0 and Arduino 3.3.12. Install Python 3.10 or later for the gateway [5], [10].
2. Copy the example firmware configuration. Set Wi-Fi, node password and board pins. Build and upload from `firmware/` with `pio run -e room -t upload`.
3. Copy the gateway example configuration. Set the node IP, node password and CoreIOT token and run `python3 gateway/app.py`. Open the PC view at `http://127.0.0.1:8080`.
4. Configure the CoreIOT profile, dashboard, RuleChain and notifications following `coreiot/README.md`. Validate local control before collecting cloud measurements.
5. Run `python3 tools/check_offline.py` for the no-socket checks or `python3 tools/check.py` on a machine that allows local server sockets. The simulator is intended for development and UI rehearsals.
6. Assemble submission evidence with the recording plan and measurements CSV. Upload to the group's repository and add verifiable links for the course submission.

# REFERENCES

[1] OhStem Education, “Giới thiệu về Yolo UNO.” [Online]. Available: <https://docs.ohstem.vn/en/latest/yolo_uno/yolo_uno_khoi_lenh/gioi_thieu_yolo_uno.html>. [Accessed Dec. 5, 2026].

[2] Core IoT, “Core IoT Platform Documentation.” [Online]. Available: <https://coreiot.io/docs/>. [Accessed Dec. 5, 2026].

[3] ThingsBoard, “RPC - HTTP API.” [Online]. Available: <https://thingsboard.io/docs/reference/http-api/rpc/>. [Accessed Dec. 5, 2026].

[4] ThingsBoard, “REST Connector.” [Online]. Available: <https://thingsboard.io/docs/iot-gateway/config/rest/>. [Accessed Dec. 5, 2026].

[5] Espressif Systems, “Arduino-ESP32 Documentation.” [Online]. Available: <https://documentation.espressif.com/arduino-esp32/en/latest/index.html>. [Accessed Dec. 5, 2026].

[6] OhStem Education, “Đo và hiển thị nhiệt độ & độ ẩm (DHT20).” [Online]. Available: <https://wiki.ohstem.vn/smart_home_uno/dht20>. [Accessed Dec. 5, 2026].

[7] Espressif Systems, “Analog to Digital Converter.” [Online]. Available: <https://docs.espressif.com/projects/arduino-esp32/en/latest/api/adc.html>. [Accessed Dec. 5, 2026].

[8] Python Software Foundation, “sqlite3 — DB-API 2.0 interface for SQLite databases.” [Online]. Available: <https://docs.python.org/3/library/sqlite3.html>. [Accessed Dec. 5, 2026].

[9] ThingsBoard, “OTA Updates.” [Online]. Available: <https://thingsboard.io/docs/user-guide/ota-updates/>. [Accessed Dec. 5, 2026].

[10] PlatformIO, “Espressif 32 v8.0.0.” [Online]. Available: <https://github.com/platformio/platform-espressif32/releases/tag/v8.0.0>. [Accessed Dec. 5, 2026].

# APPENDIX

**AI assistance declaration.** AI assisted with the initial firmware and gateway code, configuration guidance, verification scripts and report drafting. Update this declaration with how the group reviewed and tested the material before submission. Hardware measurements, video and members' contributions must reflect the group's actual work.

**Evidence inventory.** Add raw timing CSV, environment details, hardware photo, CoreIOT screenshots, dashboard-generated notifications, repository revision and video timestamps for each item claimed in the self-assessment.
