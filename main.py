import sys
import os
from ftplib import FTP
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QLineEdit, QPushButton, QLabel, QTextEdit, QProgressBar, 
    QTreeView, QTreeWidget, QTreeWidgetItem, QSplitter, QHeaderView,
    QToolBar, QStyle, QFileIconProvider
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QModelIndex, QDir
from PyQt6.QtGui import QFileSystemModel, QIcon, QAction

class FTPWorker(QThread):
    progress = pyqtSignal(int)
    status = pyqtSignal(str)
    list_ready = pyqtSignal(list)
    finished = pyqtSignal(bool, str)

    def __init__(self, config, task_type='list', data=None):
        super().__init__()
        self.config = config
        self.task_type = task_type
        self.data = data # Could be list of files for upload or path for listing

    def run(self):
        try:
            ftp = FTP()
            ftp.connect(self.config['host'], int(self.config['port']))
            ftp.login(self.config['user'], self.config['password'])
            
            if self.config['path']:
                ftp.cwd(self.config['path'])

            if self.task_type == 'list':
                items = []
                # Use MLSD if available, else NLST/LIST
                try:
                    for name, facts in ftp.mlsd():
                        items.append({'name': name, 'type': facts['type']})
                except:
                    # Fallback for older servers
                    names = ftp.nlst()
                    for name in names:
                        # Crude way to check if directory
                        try:
                            ftp.cwd(name)
                            ftp.cwd('..')
                            items.append({'name': name, 'type': 'dir'})
                        except:
                            items.append({'name': name, 'type': 'file'})
                
                self.list_ready.emit(items)
                self.finished.emit(True, "Directory listing complete.")

            elif self.task_type == 'upload':
                files = self.data
                total_files = len(files)
                for i, file_path in enumerate(files):
                    filename = os.path.basename(file_path)
                    self.status.emit(f"Uploading {filename}...")
                    
                    with open(file_path, 'rb') as f:
                        file_size = os.path.getsize(file_path)
                        uploaded_size = 0
                        def callback(chunk):
                            nonlocal uploaded_size
                            uploaded_size += len(chunk)
                            self.progress.emit(int((uploaded_size / file_size) * 100))
                        
                        ftp.storbinary(f'STOR {filename}', f, callback=callback)
                
                self.finished.emit(True, f"Uploaded {total_files} file(s).")

            ftp.quit()
        except Exception as e:
            self.finished.emit(False, str(e))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("KIBONE FTP Browser")
        self.setMinimumSize(1000, 700)
        
        self.current_remote_path = "/"
        self.ftp_config = {}
        
        # Navigation History
        self.local_history = []
        self.remote_history = []
        
        self.setup_ui()
        self.apply_styles()

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        self.layout = QVBoxLayout(central_widget)

        # Connection Header
        conn_layout = QHBoxLayout()
        self.host_input = QLineEdit()
        self.host_input.setPlaceholderText("Host")
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("Username")
        self.pass_input = QLineEdit()
        self.pass_input.setPlaceholderText("Password")
        self.pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.port_input = QLineEdit("21")
        self.port_input.setFixedWidth(50)
        
        self.btn_connect = QPushButton("Connect")
        self.btn_connect.clicked.connect(self.connect_ftp)
        
        conn_layout.addWidget(self.host_input)
        conn_layout.addWidget(self.user_input)
        conn_layout.addWidget(self.pass_input)
        conn_layout.addWidget(self.port_input)
        conn_layout.addWidget(self.btn_connect)
        self.layout.addLayout(conn_layout)

        # Splitter for Browsers
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # --- Local Side ---
        local_container = QWidget()
        local_layout = QVBoxLayout(local_container)
        local_layout.setContentsMargins(0, 0, 0, 0)
        
        local_header = QHBoxLayout()
        local_header.addWidget(QLabel("<b>Local Browser</b>"))
        
        self.btn_local_back = QPushButton()
        self.btn_local_back.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowBack))
        self.btn_local_back.setObjectName("nav_btn")
        self.btn_local_back.setFixedWidth(35)
        self.btn_local_back.setEnabled(False)
        self.btn_local_back.clicked.connect(self.on_local_back)
        local_header.addWidget(self.btn_local_back)

        self.btn_local_up = QPushButton()
        self.btn_local_up.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowUp))
        self.btn_local_up.setObjectName("nav_btn")
        self.btn_local_up.setFixedWidth(35)
        self.btn_local_up.clicked.connect(self.on_local_up)
        local_header.addWidget(self.btn_local_up)

        self.local_path_label = QLineEdit(QDir.homePath())
        self.local_path_label.setReadOnly(True)
        local_header.addWidget(self.local_path_label, 1)
        local_layout.addLayout(local_header)

        self.local_model = QFileSystemModel()
        self.local_model.setRootPath(QDir.rootPath())
        
        self.local_tree = QTreeView()
        self.local_tree.setModel(self.local_model)
        self.local_tree.setRootIndex(self.local_model.index(QDir.homePath()))
        self.local_tree.setDragEnabled(True)
        self.local_tree.setColumnWidth(0, 250)
        self.local_tree.doubleClicked.connect(self.on_local_double_click)
        local_layout.addWidget(self.local_tree)
        
        # --- Remote Side ---
        remote_container = QWidget()
        remote_layout = QVBoxLayout(remote_container)
        remote_layout.setContentsMargins(0, 0, 0, 0)

        remote_header = QHBoxLayout()
        remote_header.addWidget(QLabel("<b>Remote Server</b>"))
        
        self.btn_remote_back = QPushButton()
        self.btn_remote_back.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowBack))
        self.btn_remote_back.setObjectName("nav_btn")
        self.btn_remote_back.setFixedWidth(35)
        self.btn_remote_back.setEnabled(False)
        self.btn_remote_back.clicked.connect(self.on_remote_back)
        remote_header.addWidget(self.btn_remote_back)

        self.btn_remote_up = QPushButton()
        self.btn_remote_up.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowUp))
        self.btn_remote_up.setObjectName("nav_btn")
        self.btn_remote_up.setFixedWidth(35)
        self.btn_remote_up.clicked.connect(self.on_remote_up)
        remote_header.addWidget(self.btn_remote_up)

        self.btn_remote_refresh = QPushButton()
        self.btn_remote_refresh.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserReload))
        self.btn_remote_refresh.setObjectName("nav_btn")
        self.btn_remote_refresh.setFixedWidth(35)
        self.btn_remote_refresh.clicked.connect(self.refresh_remote)
        remote_header.addWidget(self.btn_remote_refresh)

        self.remote_path_label = QLineEdit("/")
        self.remote_path_label.setReadOnly(True)
        remote_header.addWidget(self.remote_path_label, 1)
        remote_layout.addLayout(remote_header)

        self.remote_tree = QTreeWidget()
        self.remote_tree.setHeaderLabels(["Name", "Type", "Size"])
        self.remote_tree.setAcceptDrops(True)
        self.remote_tree.setDragDropMode(QTreeWidget.DragDropMode.DropOnly)
        self.remote_tree.doubleClicked.connect(self.on_remote_double_click)
        remote_layout.addWidget(self.remote_tree)

        self.splitter.addWidget(local_container)
        self.splitter.addWidget(remote_container)
        self.layout.addWidget(self.splitter)

        # Bottom Status
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.layout.addWidget(self.progress_bar)

        self.log_terminal = QTextEdit()
        self.log_terminal.setReadOnly(True)
        self.log_terminal.setFixedHeight(100)
        self.layout.addWidget(self.log_terminal)

        # Drop handler for Remote Tree
        self.remote_tree.dropEvent = self.handle_drop_on_remote

    def log(self, msg):
        self.log_terminal.append(f"> {msg}")

    def connect_ftp(self):
        self.ftp_config = {
            'host': self.host_input.text(),
            'user': self.user_input.text(),
            'password': self.pass_input.text(),
            'port': self.port_input.text(),
            'path': self.current_remote_path
        }
        self.refresh_remote()

    def refresh_remote(self):
        self.log("Refreshing remote directory...")
        self.worker = FTPWorker(self.ftp_config, 'list')
        self.worker.list_ready.connect(self.populate_remote)
        self.worker.finished.connect(self.on_worker_done)
        self.worker.start()

    def populate_remote(self, items):
        self.remote_tree.clear()
        
        # Add ".." for back navigation if not at root
        if self.current_remote_path != "/":
            parent_item = QTreeWidgetItem(self.remote_tree, ["..", "dir", ""])
            parent_item.setIcon(0, self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogToParent))

        for item in items:
            tree_item = QTreeWidgetItem(self.remote_tree, [item['name'], item['type'], ""])
            if item['type'] == 'dir':
                tree_item.setIcon(0, self.style().standardIcon(QStyle.StandardPixmap.SP_DirIcon))
            else:
                tree_item.setIcon(0, self.style().standardIcon(QStyle.StandardPixmap.SP_FileIcon))
        
        self.remote_path_label.setText(self.current_remote_path)

    def on_local_double_click(self, index):
        if self.local_model.isDir(index):
            path = self.local_model.filePath(index)
            # Add current to history
            self.local_history.append(self.local_path_label.text())
            self.btn_local_back.setEnabled(True)
            
            self.local_tree.setRootIndex(self.local_model.index(path))
            self.local_path_label.setText(path)

    def on_local_back(self):
        if self.local_history:
            prev_path = self.local_history.pop()
            self.local_tree.setRootIndex(self.local_model.index(prev_path))
            self.local_path_label.setText(prev_path)
            self.btn_local_back.setEnabled(len(self.local_history) > 0)

    def on_local_up(self):
        current_path = self.local_path_label.text()
        parent_path = os.path.dirname(current_path)
        if os.path.exists(parent_path) and parent_path != current_path:
            self.local_history.append(current_path)
            self.btn_local_back.setEnabled(True)
            self.local_tree.setRootIndex(self.local_model.index(parent_path))
            self.local_path_label.setText(parent_path)

    def on_remote_back(self):
        if self.remote_history:
            prev_path = self.remote_history.pop()
            self.current_remote_path = prev_path
            self.ftp_config['path'] = self.current_remote_path
            self.btn_remote_back.setEnabled(len(self.remote_history) > 0)
            self.refresh_remote()

    def on_remote_up(self):
        if self.current_remote_path != "/":
            self.remote_history.append(self.current_remote_path)
            self.btn_remote_back.setEnabled(True)
            
            self.current_remote_path = os.path.dirname(self.current_remote_path.rstrip('/'))
            if not self.current_remote_path: self.current_remote_path = "/"
            self.ftp_config['path'] = self.current_remote_path
            self.refresh_remote()

    def on_remote_double_click(self, index):
        item = self.remote_tree.currentItem()
        if not item: return
        
        name = item.text(0)
        item_type = item.text(1)
        
        if item_type == 'dir':
            self.remote_history.append(self.current_remote_path)
            self.btn_remote_back.setEnabled(True)
            
            if name == "..":
                self.current_remote_path = os.path.dirname(self.current_remote_path.rstrip('/'))
                if not self.current_remote_path: self.current_remote_path = "/"
            else:
                self.current_remote_path = os.path.join(self.current_remote_path, name)
            
            self.ftp_config['path'] = self.current_remote_path
            self.refresh_remote()

    def handle_drop_on_remote(self, event):
        if event.mimeData().hasUrls():
            files = [u.toLocalFile() for u in event.mimeData().urls()]
            self.upload_files(files)
            event.accept()
        else:
            event.ignore()

    def upload_files(self, files):
        if not self.ftp_config.get('host'):
            self.log("Error: Not connected to FTP.")
            return

        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.log(f"Starting upload of {len(files)} file(s)...")
        
        self.worker = FTPWorker(self.ftp_config, 'upload', files)
        self.worker.status.connect(self.log)
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.finished.connect(self.on_upload_finished)
        self.worker.start()

    def on_upload_finished(self, success, msg):
        self.log(msg)
        self.progress_bar.setVisible(False)
        if success:
            self.refresh_remote()

    def on_worker_done(self, success, msg):
        if not success:
            self.log(f"Error: {msg}")

    def apply_styles(self):
        self.setStyleSheet("""
            QMainWindow { background-color: #1a1a1a; color: white; }
            QWidget { color: #eee; }
            QLineEdit { 
                background-color: #2c2c2c; border: 1px solid #444; 
                padding: 5px; border-radius: 3px; color: white;
            }
            QPushButton {
                background-color: #3498db; border: none; padding: 5px;
                border-radius: 3px; font-weight: bold;
            }
            QPushButton:hover { background-color: #2980b9; }
            QPushButton#nav_btn {
                padding: 0px;
                font-size: 18px;
            }
            QTreeView, QTreeWidget {
                background-color: #222; border: 1px solid #333;
                gridline-color: #333;
            }
            QHeaderView::section {
                background-color: #333; color: white; padding: 4px;
                border: 1px solid #222;
            }
            QTextEdit { background-color: #000; color: #00ff00; font-family: monospace; }
            QProgressBar { border: 1px solid #444; text-align: center; background: #111; }
            QProgressBar::chunk { background-color: #3498db; }
        """)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
