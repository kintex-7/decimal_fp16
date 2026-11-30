import sys
import struct

try:
    import ftd2xx as ft
except ImportError:
    print("[ERROR] 'ftd2xx' library not found. Install it via 'pip install ftd2xx'.")
    sys.exit(1)

print("[INFO] Opening connection to external FTDI module via D2XX...")
try:
    # Open the first available FTDI device channel (typically Channel A)
    d = ft.open(0)
except Exception as e:
    print(f"[ERROR] Could not open FTDI device: {e}")
    print("[HINT] Make sure the FTDI D2XX drivers are installed on this PC.")
    sys.exit(1)

# Configure FTDI chip into Synchronous FIFO / DPTI mode 
# (BitMode = 0x40 enables Synchronous FIFO mode, Mask = 0xFF sets all 8 data pins)
d.setBitMode(0xFF, 0x40)
d.setLatencyTimer(2)
#d.purge(ft.FT_PURGE_RX | ft.FT_PURGE_TX)
# 1 = Purge RX, 2 = Purge TX, 3 = Purge Both
d.purge(3)
d.setTimeouts(5000, 5000) # 5-second timeout

# 12 Bytes Payload (Coordinates x and c in little-endian FP16)
# Gives 16'h3CF8 -> Lower 8 bits = 0xF8 (1111_1000)
payload = bytes([
    0x40, 0x3A,  # x[0] = 0.8125 (13/16)
    0x00, 0x39,  # x[1] = 0.625  (5/8)
    0x80, 0x37,  # x[2] = 0.4375 (7/16)
    0x00, 0x00,  # c[0] = 0.0
    0x00, 0x00,  # c[1] = 0.0
    0x00, 0x00   # c[2] = 0.0
])

print("[INFO] Streaming 12 coordinate bytes to FPGA...")
try:
    # 1. Write the 12 coordinate bytes to the FPGA via DPTI
    d.write(payload)
    
    print("[INFO] Waiting for 2-byte FP16 distance result from FPGA...")
    # 2. Read back the 2-byte distance result (Low byte then High byte)
    response = d.read(2)
    
    if len(response) == 2:
        raw_val = struct.unpack('<H', response)[0]
        print(f"[SUCCESS] Received 3D Distance FP16 Result from FPGA: 16'h{raw_val:04x}")
    else:
        print("[ERROR] Incomplete read response from FPGA (Timeout or handshake stall).")

except Exception as e:
    print(f"[ERROR] Transfer failed during execution: {e}")

finally:
    # Clean up: Reset bitmode to normal and close device
    d.setBitMode(0x00, 0x00)
    d.close()
    print("[INFO] DPTI connection closed cleanly.")