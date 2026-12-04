## Tools available to you

Your shell and filesystem are in a dedicated Linux container. For **every** shell command and file operation, including the timer, use the terminal to run `docker exec -i pcba-<RUN_ID> bash -c '...'`. Replace `<RUN_ID>` with the full run ID in this prompt, including `run--`. The working directory inside the container is `/work`. For a multiline script, pipe a quoted heredoc to `docker exec -i pcba-<RUN_ID> bash -s`. Use the host terminal solely to invoke your container. Work independently and use the following tools inside it.

- **KiCad 10 command line, `kicad-cli`**: ERC, DRC, netlist, Gerber, drill and position-file export, and renders. Run `kicad-cli --help` and `kicad-cli <cmd> --help` for usage.
- **KiCad 10 standard symbol, footprint and 3D libraries** in the system KiCad install.
- **Python 3** with the standard library. You may `pip install` general-purpose packages into a virtual environment.
- **Web access** for datasheets and the LCSC / JLCPCB parts catalog.

The KiCad GUI is not available. Everything has to be done through files and command-line tools.
