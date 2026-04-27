# KIBONE FTP Browser

**KIBONE FTP Browser** is a modern, high-performance, and user-friendly FTP client built with Python and PyQt6. It features a dual-pane interface that allows for seamless file management between your local machine and a remote FTP server.

![License](https://img.shields.io/github/license/Bharanipbk/ftpbrowser)
![Python](https://img.shields.io/badge/python-3.8%2B-blue)
![PyQt6](https://img.shields.io/badge/PyQt6-6.6%2B-green)

## Features

- **Dual-Pane Interface**: Side-by-side view of local and remote file systems.
- **Drag & Drop Upload**: Simply drag files from your local browser and drop them into the remote pane to start an upload.
- **Smart Navigation**:
  - **Back History (←)**: Navigate back through your previously visited paths.
  - **Up Directory (↑)**: Quick access to parent directories.
  - **Refresh (↻)**: Real-time remote directory updates.
- **Non-Blocking Operations**: Multi-threaded architecture ensures the UI remains responsive during large file transfers.
- **Modern Dark Theme**: A sleek, premium aesthetic designed for efficiency and style.
- **Detailed Logging**: Terminal-style status log for monitoring connection and transfer progress.
- **Real-time Progress**: Visual progress bars for tracking file uploads.

## Installation

### Prerequisites

- Python 3.8 or higher
- `pip` (Python package manager)

### Steps

1. **Clone the repository**:
   ```bash
   git clone https://github.com/Bharanipbk/ftpbrowser.git
   cd ftpbrowser
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. **Launch the application**:
   ```bash
   python main.py
   ```

2. **Connect to your server**:
   - Enter the FTP **Host**, **Username**, and **Password**.
   - (Optional) Modify the **Port** (default: 21).
   - Click **Connect**.

3. **Navigate & Transfer**:
   - Use the **Local Browser** (Left) to find files on your computer.
   - Use the **Remote Server** (Right) to browse your FTP folders.
   - **Double-click** folders to enter them.
   - **Drag** any file or folder from the left pane to the right pane to upload.

## Built With

- [PyQt6](https://pypi.org/project/PyQt6/) - The GUI framework.
- [ftplib](https://docs.python.org/3/library/ftplib.html) - Standard Python library for FTP protocol.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Author

**Bharani Kumar** - [GitHub](https://github.com/Bharanipbk)

---
*Created with ❤️ by Antigravity*
