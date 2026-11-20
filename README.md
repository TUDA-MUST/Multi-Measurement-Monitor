# Multi-Measurement-Monitor (MMM)
[![Badge_must](https://img.shields.io/badge/Made_by-MUST-blue)](https://www.etit.tu-darmstadt.de/must/home_must/index.en.jsp)
[![Built with GTK](https://img.shields.io/badge/Built%20w%2F-GTK3.0+-blue)](https://www.gtk.org/)

The **Multi-Measurement-Monitor (MMM)** is a simple-to-use monitoring and synchronization application that allows various clients (microcontrollers or PCs) to configure, perform, and record measurements through a unified interface.

---

## ✨ Key Features

- System-agnostic **TCP interface** for microcontrollers and PCs  
- Clients can dynamically request **GUI configuration interfaces**  
- **Timestamp synchronization** across all clients  
- **Live monitoring** of measurement channels  

---

## 📊 Time Synchronization Example

<p align="center">
  <img src="doc/local40min.svg" width="44.5%" />
  <img src="doc/global40min.svg" width="45%" />
</p>



Drift of raw local times of two ESP32-S3 sync clients sampling a 100 Hz digital signal 40 minutes into the measurement at 4,000 samples per second (left) vs. synchronized global time through MMM (right) over a 20 ms window. The software solution mitigates the need for millisecond-precision RTC modules to synchronize sensors to compensate for clock drift, which could be up to 290ms per hour in the worst case scenario for clocks with +/-40ppm precision.

---

## 🚀 First Steps

### Installation

To use MMM, download the newest, system specific application under [Releases](https://github.com/TUDA-MUST/Multi-Measurement-Monitor/releases)
or compile the project for your target platform yourself. 

**Tested binaries:**
- **Ubuntu 24.04:**  
- **Windows 10:**   
  > Requires the dependencies located in the `WinApp` directory. You can find the application under the "Bin" directory.

---

### Network Setup

Before starting the application:

1. Create or connect to a Wi-Fi hotspot that clients can connect to. Clients, utilizing [`/lib/tcp_client_network.h`](https://github.com/TUDA-MUST/Multi-Measurement-Monitor/tree/main/lib) without reconfiguring the network credentials through a serial terminal (non-volatile setting) before connecting to a network, will look for the following WiFi network:

   **SSID:** ``MultiFerroSpot``  
   **Password:** ``12345qwe``  
   A lot of microcontollers, e.g. ESP32-S3, only support ``2.4 GHz`` WiFi, so you may need to configure your network to support that band.

3. MMM will periodically broadcast a UDP message to Port 5000 containing  
   `"SERVER_ALIVE"` to make itself detectable by clients.
4. Through the broadcast clients can obtain the host IP and connect to the MMM under TCP Port 8080 via a Handshake package.

---

### Running the Application

- **Windows:**  
  A terminal opens alongside the main window, displaying warnings, errors, and system messages.
- **Linux:**  
  Messages are only visible when starting MMM from a terminal.

This output also confirms whether MMM detected the correct IP address within the hotspot network for broadcasting.

---

## 🧪 Performing a Measurement

Once connected, each client tab contains:

- **Left panel:** Client-specific settings  
- **Center:** Live monitor  
- **Right panel:** Standard actions  

Available actions:
- Individual **Start / Stop**
- **Load JSON Settings**
- Use default or modified settings
- **Export measurement data** as `.csv` or `.hdf5`
- **Select plotted Channels** in live monitor
- **Autoscaling enabled** scales live monitor to bigger values
- **Fast drawing routine** reduces drawing calculations for weaker PCs

![Client Tab](doc/sync_client.png)


**Data expectations:**
- Measurement values: `float`
- Timestamps: microseconds (`float`)

### Measurement Storage and Recovery

- Measurement data is allocated in 512 KiB chunks, up to 12,000,000 chunks (6.29 TB / 5.72 TiB of measurement data). MMM stops the measurement when this configured page limit is reached; the host may run out of memory before reaching this theoretical limit and stop earlier.
- Filled chunks are also appended to a temporary autosave file. This helps preserve data if MMM or a client crashes. The autosave data does not contain compensated global timestamps, and the temporary file is deleted after a successful export.


---

## 🔧 Setting Up Clients

Client-side interaction is largely handled by the provided Arduino library:

[`/src/lib/tcp_client_network.h`](https://github.com/TUDA-MUST/Multi-Measurement-Monitor/tree/main/src/lib)


### Required Client Workflow

1. Call `discoverHostUDP()` to find the MMM host via UDP broadcast  
2. Call `connectToHost()` to connect on **TCP port 8080**  
3. Call `sendHandshakePackage()` with a settings-config JSON  
4. Wait for settings, apply them, then start measuring   
5. Send data and handle incoming packages:
   - Discard `PING` packages
   - Echo `TIMESTAMP` packages with local time in µs (`float`) appended
   - Stop measuring on `STOP` packages
6. Reset the connection after measurement completion

After a client connects and sends its handshake, MMM automatically creates a client tab and builds its settings interface from the handshake configuration.

A full basic example is provided under [/clients/basic_complete_example/basic_complete_example.ino](https://github.com/TUDA-MUST/Multi-Measurement-Monitor/blob/main/clients/basic_complete_example/basic_complete_example.ino), while more complex internally used clients are found under [`/clients/`](https://github.com/TUDA-MUST/Multi-Measurement-Monitor/tree/main/clients) in general.

The lib, as well as the exampleclients are both written in the Arduino IDE for an ESP32-S3 using 2.4GHz WiFi to connect to a Hotspot running the MMM.

A software-only test client is also available at [`/clients/dummy_client/`](https://github.com/TUDA-MUST/Multi-Measurement-Monitor/tree/main/clients/dummy_client). By default, it connects to MMM on the same machine via localhost (`127.0.0.1`); use `--host` to connect to MMM on another machine. It generates sample signals and can be used to try measurements and CSV or HDF5 exports without a microcontroller.

---

## 🔌 Interfaces and Configurations

### 📄 JSON Files

Two types of JSON files are used:

#### 1. Handshake Configuration (Client → MMM)

Sent as payload of the `HANDSHAKE` package. Contains:

- `gui_handle` – Client name in GUI and CSV exports 
- `channel_names` – optional array of Channel names (array size must match float number), fallback to CHANx available  (see [`/clients/HEX32_MMM_Integration/def_settings_config.json`](https://github.com/TUDA-MUST/Multi-Measurement-Monitor/blob/main/clients/HEX32_MMM_Integration/def_settings_config.json))
- `float_number` – Number of floats per sample  
  > Includes timestamp (e.g. `4 = 3 channels + 1 timestamp`)  
- `settings` – Array describing GUI settings

Example: [`/clients/basic_complete_example/basic_complete_example.json`](https://github.com/TUDA-MUST/Multi-Measurement-Monitor/blob/main/clients/basic_complete_example/basic_complete_example.json)

#### 2. Settings JSON (MMM → Client)

Used when:
- Clicking **Load JSON Settings…**
- Sending a `SETTINGS` package from MMM to client to start a measurement

Contains:
- `microcontroller_handle : value` pairs

Example: [`/clients/basic_complete_example/loadable_settings.json`](https://github.com/TUDA-MUST/Multi-Measurement-Monitor/blob/main/clients/basic_complete_example/loadable_settings.json)

---

### ⚙️ Settings Configuration

Each setting is one of two types:

- **combo** – Dropdown with selectable options  
- **entry** – Free-form input field  

#### Required Fields

- `gui_handle` – Label shown in MMM GUI  
- `microcontroller_handle` – Internal identifier  
- `type` – `combo` or `entry`  
- `datatype` – Data type of the setting  
- `default` – Default value  
- `options` – Required only for `combo`, array of options for dropdown menu  

#### Supported Datatypes

- `uint8`
- `uint8_hex` (displayed as hex, e.g. registers)
- `uint32`
- `uint64`
- `int32`
- `char[256]`
- `float`

---

## 📤 Measurement Export

MMM can export measurements as `.csv` or `.hdf5`. 

### CSV structure 

1. The client name and export timestamp
2. The sent timestamp synchronization records
3. The received timestamp synchronization records
4. The client-local times of the echoes
5. The CSV header, prefixed with `###`, followed by the configured channel names and `GLOBAL_TIME_UTC`. The last measurement value is always the mandatory client-local (microcontroller) timestamp in microseconds; its column name is configurable (shown as `Time_us` in the example). This marker identifies the start of the actual CSV table.
6. Measurement data until EOF

The synchronization metadata occupies lines 2–4, so the CSV header is always on line 5 and measurement data starts on line 6.

### Example
```
Example_All_Settings_Client - 2026-03-30_11-36-51_UTC

Sent timestamps at: 2026-03-30 11:36:39.395;2026-03-30 11:36:44.001;2026-03-30 11:36:49.002

Received timestamps at: 2026-03-30 11:36:39.689;2026-03-30 11:36:44.027;2026-03-30 11:36:49.029

Local times of echo: 15198232.0;19537232.0;24537232.0

### Voltage_V;Current_mA;Temperature_degC;Time_us;GLOBAL_TIME_UTC

0.000000;0.000000;25.000000;15199079.000000;2026-03-30 11:36:39.568031

0.002083;0.026180;25.000000;15199124.000000;2026-03-30 11:36:39.568076

```

The CSV export terminal report also includes the R² value for the global-time fit.

### HDF5 structure

The HDF5 file stores measurement and synchronization data in named datasets:

- `/measurements` – 2D array of `float32` values with shape `[samples, channels]`. Each row contains the channel values followed by the client-local timestamp in microseconds.
- `/global_time_utc` – 1D `float64` array with one fitted UTC Unix timestamp in seconds per sample.
- `/channel_names` – 1D array of UTF-8 channel names corresponding to the columns in `/measurements`.
- `/client_name` and `/export_time_utc` – single-value UTF-8 datasets identifying the client and export time.
- `/time_fit` – 1D `float64` array containing the global-time fit parameters: slope, offset, and reference UTC time.
- `/time_sync/sent_utc` and `/time_sync/received_utc` – 2D `int64` arrays with shape `[echoes, 2]`, storing each timestamp as Unix seconds and nanoseconds.
- `/time_sync/local_time` – 1D `float32` array containing the client-local timestamp in microseconds for each synchronization echo.


---

## 📡 TCP Packages


Communication between the MMM host and its clients is performed using custom TCP packages.
Each package follows a fixed binary layout.

---

### General Package Layout

Every TCP package is sent in the following order:

1. **package_type** (`uint8`)  
   Identifies the type of the package.

2. **package_size** (`uint32`)  
   Size of the payload in bytes (payload only, header excluded).

3. **package payload** (`unsigned char *`)  
   Raw payload data whose structure depends on the package type.


### Package Types


PING_PACKAGE (0)
- Direction: MMM -> Client
- Purpose: Keep-alive probing
- Payload: None (16-bytes zeroed)
- Client behavior:
  Discard the package.

---

STOP_PACKAGE (1)
- Direction: MMM -> Client
- Purpose: Stop an active measurement
- Payload: None
- Client behavior:
  - Stop sampling immediately
  - Finalize measurement
  - Prepare for connection reset

---

SETTINGS_PACKAGE (2)
- Direction: MMM -> Client
- Purpose: Transfer measurement settings and start a measurement
- Payload type: JSON encoded settings values
- Payload content:
  Plain settings JSON containing key–value pairs of the form:

  microcontroller_handle : value

- Client behavior:
  - Parse the JSON
  - Apply all received settings
  - Start measuring

---

DATA_PACKAGE (3)
- Direction: Client -> MMM
- Purpose: Transfer measurement samples
- Payload type: single or multiple binary float arrays
- Payload layout:

  value_1, value_2, ..., value_N

  value_1, value_2, ..., value_N 

  ...

  where:
  - All values are of type float
  - The last value is always the local timestamp in microseconds
  - N must match the float_number specified in the handshake

- MMM behavior:
  Samples are written into dynamically allocated measurement-buffer chunks and appended to the temporary autosave file as chunks are filled.

---

TIMESTAMP_PACKAGE (4)
- Direction: MMM -> Client -> MMM (echo)
- Purpose: Time synchronization
- Payload (MMM -> Client): binary timestamp of MMM
- Payload (Client -> MMM):
  Single float representing the client’s local time in microseconds appended to binary timestamp of MMM
- Client behavior:
  - Append local timestamp
  - Echo the package back to the MMM

- MMM usage:
  Timestamp echos are used to compute a global time model and compensate clock drift.

---

HANDSHAKE_PACKAGE (5)
- Direction: Client -> MMM
- Purpose: Initial client registration
- Payload type: JSON encoded settings config
- Payload content:
  - GUI handle and metadata
  - Number of floats per sample
  - Settings configuration description

- MMM behavior:
  - Creates a new client tab
  - Builds the settings UI


---

<!--

# Multi-Measurement-Monitor

[![Badge](https://img.shields.io/badge/Built%20w%2F-GTK3.0+-blue)](https://www.gtk.org/)


The Multi-Measurement-Monitor (MMM) provides a simple to use program for various clients to setup and record a measurement. Highlights are

- systemagnostic TCP interface (microcontrollers or PC) for clients
- clients can dynamically request GUI interface to configure settings 
- synchronisation of client timestamps
- live monitoring of channels

![Chain](/src/sync.png)
Drift of of raw local times of ESP32-S3 sync clients recording a 50Hz digital singal after two hours (left) vs synchronized global time through MMM (right).

## First steps

To use the MMM download the working binaries or compile the project towards your target. There are two tested binaries, a version tested for Ubuntu 24.04 under /C_GUI_Host/MultiMeasurementMonitor and a version tested for Windows10 under/C_GUI_Host/WinApp/bin//MultiMeasurementMonitor.exe which requires the dependencies from the WinApp diretory.

Before starting the application create a WiFi hotspot to which the clients can connect. The MMM will broadcast a UDP message reading "SERVER_ALIVE" every few seconds in what it assumes to be the hotspot to be detectable by clients.

After starting the application on Windows a terminal will open in addtion to the main window. There warnings errors and other system messages will be printed. On linux those will only be available if the application is started through a terminal. There you will e.g. see if the application found the IP adress of your device in your hotspot.

The MMM expects all measurement data it is send to be of datatype "float" and timestamps from clients to be in microsenconds of datatype "float".

---

## Perorming a mesurement

After connecting a client will have a tab set up with its settings on the left panel a live monitor in the middle and the standard actions on the right.

Those are individual start/ stop buttons as well as a load json button to load a settings file for the client. Other options are using the default settings values reported upon connection or altering settings in the client tab. Recorded measurements can be exported as CSV or HDF5.

![Chain](/src/sync_client.png)

---

## Setting up Clients

Much of the work of interfacing with the MMM is handled by the provided Arduino library (/lib/tcp_client_network.h). Nonetheless there are guidelines a client must follow for a working interaction. 

1. Use dicoverHostUDP() to get the IP-Adress of the Host in the network through the UDP-broadcast
2. Use conntectToHost() to connect to to the MMM-Host on Port 8080.
3. Use sendHandshakePackage() to send the settings-config json required to the MMM in order to build the client tab
4. wait for settings, apply them and then start measuring (see SyncClient).
5. Send data and handle incoming packages (Discard PING Packages, echo TIMESTAMP Packages with appended local time in µs as float, stop measuring on STOP Package).
6. Reset connection after a measurement completes.


---

## Interfaces and Configurations



### JSON-Files

Two types of json files are involved in configuring clients. The first one is the config file the client sends to the MMM as payload in the HANDSHAKE Package. The config json contains three fields:

- gui_handle: name of the client in the GUI and in saved .csv files
- float_number: The number the of floats a client will send per sample (incl. timestamp, e.g. 4 = 3 channels + 1 timestamp)
- settings: an array of settings containting the settings configuration for the GUI.

The other type of json are plain settings. Those are used either upon pressing "Load JSON Settings..." or as payload in a SETTINGS packagae the MMM sends the client to start a measurement. Those files simply contain the microcontroller_handle of a setting as field name alongside a value for that field.

For examples look into /json_examples/.

### Settings Configuration

Every setting can be on of two types: combo or entry. A combo needs an array of choosable options and creates a dropdown to choose from, while an entry doesn't need options in the config file and is simple an input field.

Each setting needs the following fields

- gui_handle: String displayed in the GUI of the MMM
- microcontroller_handle: background handle for setting
- type: combo or entry
- datatype: datatype of setting
- default: default value for setting upon intialization
- options: field only required for for combos 

Settings can be of datatype:

- "uint8"
- "uint8_hex" 
   -> same as uint8, but displayed as hex, for configurations (e.g registers)
- "uint32"
- "uint64"
- "int32"
- "char[256]"
- "float"

### CSV-Export

Measurement data can be exported as a .csv file. Those files are built in a set pattern:

1. The first line contains the name of the client and the time the .csv file was written.
2. The following lines contain the sent and received timestamp synchronization records, followed by the client-local times of the echoes.
3. Header line for the configured measurement channel names, including the client-local timestamp in the last measurement column, and GLOBAL_TIME_UTC. The timestamp column name is configured by the client (shown as Time_us in the example).
4. Actual measurement data until end of file.

E.g:

Example_All_Settings_Client - 2026-03-30_11-36-51_UTC
Sent timestamps at: 2026-03-30 11:36:39.395;2026-03-30 11:36:44.001;2026-03-30 11:36:49.002
Received timestamps at: 2026-03-30 11:36:39.689;2026-03-30 11:36:44.027;2026-03-30 11:36:49.029
Local times of echo: 15198232.0;19537232.0;24537232.0
### Voltage_V;Current_mA;Temperature_degC;Time_us;GLOBAL_TIME_UTC
0.000000;0.000000;25.000000;15199079.000000;2026-03-30 11:36:39.568031
0.002083;0.026180;25.000000;15199124.000000;2026-03-30 11:36:39.568076


### TCP-Packages

TCP Packages are of different types depending on the use case. Each package starts with one byte of package_type and for bytes of package_size (only size of payload *package) and the *package payload of varying size. 

typedef enum {
    PING_PACKAGE      = 0,
    STOP_PACKAGE      = 1,
    SETTINGS_PACKAGE  = 2,
    DATA_PACKAGE      = 3,
    TIMESTAMP_PACKAGE = 4,
    HANDSHAKE_PACKAGE = 5
} PackageType_e;

typedef struct {
    PackageType8_t package_type;
    uint32_t package_size;
    unsigned char *package;
} TcpPackage;


---


-->
