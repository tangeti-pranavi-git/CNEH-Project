# CN & Ethical Hacking Mini Lab 🌐

A comprehensive **Streamlit-based interactive educational application** for learning Computer Networks and Ethical Hacking concepts, including framing techniques, error detection, and routing algorithms.

## 📋 Overview

This application provides hands-on demonstrations of three critical networking concepts with interactive visualizations and downloadable logs:

1. **Framing Visualizer** - Explore data framing techniques
2. **CRC Playground** - Understand cyclic redundancy checks
3. **Distance Vector Routing Simulator** - Simulate and analyze routing protocols

## ✨ Features

### 1. Framing Visualizer
Demonstrates three framing methods for data link layer communication:

- **Character Count Framing**: Prepends payload length as a 1-byte header
- **Character Stuffing**: Uses FLAG (F) and ESC (E) characters to delimit frames and handle special characters
  - Escapes any FLAG or ESC inside the payload with a preceding ESC
- **Bit Stuffing (HDLC)**: Implements HDLC-style bit stuffing
  - Inserts a 0 bit after any run of five consecutive 1s
  - Prevents flag bit patterns from appearing in payload data

**Interactive Features:**
- Real-time text input with instant visualization
- Hex display of framed data
- Round-trip encoding/decoding verification
- Downloadable logs

### 2. CRC Playground
Interactive cyclic redundancy check (CRC) calculator and verifier:

**Supported CRC Polynomials:**
- **CRC-12** (poly: 0x80F, width: 12 bits)
- **CRC-16 IBM** (poly: 0x8005, width: 16 bits)
- **CRC-CCITT** (poly: 0x1021, width: 16 bits)

**Features:**
- Compute CRC codes for any ASCII message
- Verify CRC checksums
- Simulate single-bit corruption detection
- Flip bits to test error detection capability
- Display CRC values in hexadecimal and binary formats
- Downloadable computation logs

### 3. Distance Vector Routing Simulator
Simulates the Distance Vector routing protocol with a built-in network topology:

**Network Topology:**
```
  A--1--B--3--C
  |    |
  4    2
  |    |
  D--1--E
```

**Features:**
- Step-by-step round execution or auto-run to convergence
- Real-time visualization of network topology with edge weights
- Dynamic routing table updates
- **Poisoned Reverse** toggle to mitigate count-to-infinity issues
- Break links to observe protocol behavior during network changes
- Event logging for protocol analysis
- Downloadable routing tables and logs

## 🚀 Installation

### Prerequisites
- Python 3.7 or higher
- pip (Python package manager)

### Step 1: Install Required Packages
```bash
pip install streamlit networkx pydot matplotlib
```

### Step 2 (Optional): Install Graphviz
For full network visualization support in the Distance Vector Routing simulator:

**Windows:**
```bash
# Using Chocolatey
choco install graphviz

# Or download from: https://graphviz.org/download/
```

**macOS:**
```bash
brew install graphviz
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get install graphviz
```

## 🏃 How to Run

### Navigate to Project Directory
```bash
cd CNEH-Project
```

### Start the Application
```bash
streamlit run stimulation_of_ftp.py
```

The app will automatically open in your default browser at `http://localhost:8501`

If it doesn't open automatically, manually navigate to the URL shown in your terminal.

## 📖 Usage Guide

### Framing Visualizer
1. Enter payload text in the input box
2. View frame representations for all three methods
3. Observe how special characters are handled
4. Use "Download log" to save detailed encoding information

**Example:**
- Input: `HELLO FLAG F and ESC E`
- See how FLAG and ESC characters are properly escaped
- Verify round-trip conversion (original → framed → recovered)

### CRC Playground
1. Enter an ASCII message
2. Select a CRC polynomial from the dropdown
3. View computed CRC value and verification status
4. (Optional) Enter a bit index to simulate corruption
5. Observe how CRC detection catches single-bit errors
6. Download computation logs for reference

**Example:**
- Input: `HELLO CRC`
- CRC-16 IBM computes a 16-bit checksum
- Flipping any bit in payload+CRC fails verification

### Distance Vector Routing
1. Observe the network topology diagram
2. Click **Run 1 Round** to advance routing algorithm by one iteration
3. Watch distance and next-hop tables update in real-time
4. Click **Run to Converge** to auto-run until convergence
5. Toggle **Poisoned Reverse** to compare behaviors
6. Click **Break Link A-B** to simulate link failure
7. Monitor count-to-infinity behavior in the event log

**Controls:**
- **Run 1 Round**: Single iteration of distance vector algorithm
- **Reset Topology**: Return to initial network state
- **Break Link A-B**: Simulate link failure (convergence with routing loops)
- **Run to Converge**: Automatically run until all distances stabilize
- **Auto-run toggle**: Continuous slow updates for observation

## 📥 Downloading Logs

Each module includes a **Download log** button to export:
- **Framing Log**: Encoding details and transformations
- **CRC Log**: Message, polynomial, CRC value, and verification results
- **DVR Log**: Final routing tables and event history

Perfect for:
- Lab reports
- Documentation
- Protocol analysis
- Educational reference

## 🔧 Technical Details

### Encoding/Decoding
- Character stuffing uses ESC (0x45) as escape character and F as flag
- Bit stuffing follows HDLC standard (5-bit insertion rule)
- All conversions support UTF-8 text with proper error handling

### CRC Algorithm
- Simple, straightforward implementation (no bit reflection)
- Works by polynomial long division
- Verifies by re-computing CRC over payload+CRC (should equal zero)

### Routing Algorithm
- Classic Bellman-Ford distance vector
- Supports poisoned reverse for loop prevention
- Tracks next-hop for each destination
- INF (9999) represents unreachable destinations

## 📚 Educational Use

This application is designed for:
- Computer Networking courses
- Protocol analysis labs
- Ethical hacking fundamentals
- Data link layer education
- Routing algorithm study

## ⚠️ Known Limitations

- Graphviz visualization requires system binaries (can fall back without it)
- Character count framing uses simplified 1-byte length (limited to 255 bytes)
- CRC implementation intentionally simplified for teaching (no bit reflection)
- Distance Vector simulator capped at 50 default max rounds for UI responsiveness

## 📝 License

Educational use for CNEH (Computer Networks & Ethical Hacking) project.

## 🤝 Support

For issues or questions:
1. Check if all dependencies are installed (`pip list`)
2. Ensure Graphviz is in system PATH (for routing visualization)
3. Review error messages in the Streamlit terminal output
4. Verify Python version is 3.7+

---

**Happy Learning! 🎓**
