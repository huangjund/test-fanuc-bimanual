# Fanuc Bimanual UDP State Listener

This repository includes a simple Python utility for verifying UDP state packets
from the Fanuc LR Mate 200iD control box. The listener expects to bind to the
compute's network interface (`192.168.1.234`) and parse packets sent by the
control box (`192.168.1.100`). Packets must start with an ASCII `F` byte and
contain 36 little-endian double-precision values (total payload size: 289
bytes).

## Usage
1. Ensure the compute is reachable at `192.168.1.234` and the control box sends
   UDP packets to the chosen port (default: `15000`).
2. Run the listener:
   ```bash
   python udp_state_listener.py --ip 192.168.1.234 --port 15000
   ```
3. Each received packet is validated for size and header byte before printing
   the decoded values. Invalid packets are reported and skipped.

Use `Ctrl+C` to stop the listener.
