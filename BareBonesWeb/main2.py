from PyQt5.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QWidget, QLineEdit, 
                           QPushButton, QHBoxLayout, QLabel, QTabWidget, QDialog, QComboBox, QSpacerItem, QSizePolicy, QProgressBar)
from PyQt5.QtWebEngineWidgets import QWebEngineView, QWebEngineSettings, QWebEngineProfile
from PyQt5.QtCore import QUrl, Qt, QSize, pyqtSignal
from PyQt5.QtGui import QFontDatabase, QFont, QIcon
from urllib.parse import quote
import sys
import json
import os
from themes import ThemeManager, ThemeManagerDialog

def get_base_path():
    return os.path.dirname(os.path.abspath(__file__))

def load_custom_font():
    font_path = os.path.join(get_base_path(), "fonts", "Product Sans Bold.ttf")
    font_id = QFontDatabase.addApplicationFont(font_path)
    if (font_id != -1):
        font_family = QFontDatabase.applicationFontFamilies(font_id)[0]
        return font_family
    return None

class SettingsDialog(QDialog):
    settingsChanged = pyqtSignal(dict)

    def __init__(self, settings, theme_manager, parent=None):
        # Add search engines management
        self.search_engines = self.load_search_engines()
        super().__init__(parent)
        self.settings = settings
        self.theme_manager = theme_manager
        self.setWindowTitle("Settings")
        self.setFixedSize(400, 300)
        self.setup_ui()

    def load_search_engines(self):
        """Load search engines from JSON file"""
        search_engines_path = os.path.join(get_base_path(), "search_engines.json")
        if os.path.exists(search_engines_path):
            with open(search_engines_path, 'r') as f:
                return json.load(f)
        return {"default": {}, "custom": {}}

    def save_search_engines(self):
        """Save search engines to JSON file"""
        search_engines_path = os.path.join(get_base_path(), "search_engines.json")
        with open(search_engines_path, 'w') as f:
            json.dump(self.search_engines, f, indent=4)

    def add_custom_engine(self, name, url):
        """Add a custom search engine"""
        if "%s" not in url:
            raise ValueError("Search URL must contain '%s' as query placeholder")
        self.search_engines["custom"][name] = {
            "url": url,
            "default": False
        }
        self.save_search_engines()
        self.update_engine_list()

    def update_engine_list(self):
        """Update the search engine dropdown"""
        self.search_engine_combo.clear()
        # Add all engines from both default and custom
        engines = {**self.search_engines["default"], **self.search_engines["custom"]}
        self.search_engine_combo.addItems(sorted(engines.keys()))
        # Add option to add new engine
        self.search_engine_combo.addItem("Add New...")

    def setup_ui(self):
        layout = QVBoxLayout()
        homepage_label = QLabel("Homepage:")
        self.homepage_input = QLineEdit(self.settings.get("homepage", "searchup:home"))
        
        # Search engine section
        search_engine_label = QLabel("Search Engine:")
        self.search_engine_combo = QComboBox()
        self.update_engine_list()
        
        # Set current engine from settings
        current_engine = self.settings.get("search_engine", "Google")
        self.search_engine_combo.setCurrentText(current_engine)
        
        # Handle "Add New..." selection
        self.search_engine_combo.currentTextChanged.connect(self.on_engine_selection)
        self.custom_engine_label = QLabel("Custom Search URL:")
        self.custom_engine_input = QLineEdit(self.settings.get("custom_search_url", ""))
        self.custom_engine_input.setPlaceholderText("https://example.com/search?q=%s")
        
        # Theme button
        theme_btn = QPushButton("Manage Themes")
        theme_btn.clicked.connect(self.show_theme_manager)
        
        # Show/hide custom URL input based on selection
        self.search_engine_combo.currentTextChanged.connect(self._on_engine_changed)
        current_engine = self.settings.get("search_engine", "Google")
        self.search_engine_combo.setCurrentText(current_engine)
        self.custom_engine_input.setVisible(current_engine == "Custom")
        self.custom_engine_label.setVisible(current_engine == "Custom")

        # Add all widgets to layout
        layout.addWidget(homepage_label)
        layout.addWidget(self.homepage_input)
        layout.addWidget(search_engine_label)
        layout.addWidget(self.search_engine_combo)
        layout.addWidget(self.custom_engine_label)
        layout.addWidget(self.custom_engine_input)
        layout.addWidget(theme_btn)
        layout.addStretch()
        
        # Save button
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.save_settings)
        layout.addWidget(save_btn)
        
        self.setLayout(layout)

    def _on_engine_changed(self, text):
        is_custom = text == "Custom"
        self.custom_engine_input.setVisible(is_custom)
        self.custom_engine_label.setVisible(is_custom)

    def show_theme_manager(self):
        dialog = ThemeManagerDialog(self.parent().theme_manager, 
                                  self.settings.get("theme", "Default Dark"),
                                  self)
        dialog.themeChanged.connect(self.on_theme_changed)
        dialog.exec_()

    def on_theme_changed(self, theme_name):
        self.settings["theme"] = theme_name
        # Save settings immediately when theme changes
        settings_path = os.path.join(get_base_path(), "settings.json")
        with open(settings_path, "w") as f:
            json.dump(self.settings, f, indent=4)
        self.settingsChanged.emit(self.settings)
        # Apply theme immediately
        self.parent().apply_theme(theme_name)

    def save_settings(self):
        self.settings["homepage"] = self.homepage_input.text()
        self.settings["search_engine"] = self.search_engine_combo.currentText()
        
        settings_path = os.path.join(get_base_path(), "settings.json")
        with open(settings_path, "w") as f:
            json.dump(self.settings, f, indent=4)
        self.settingsChanged.emit(self.settings)
        self.accept()

    def on_engine_selection(self, text):
        if text == "Add New...":
            from PyQt5.QtWidgets import QInputDialog, QMessageBox
            name, ok = QInputDialog.getText(self, "Add Search Engine", "Engine Name:")
            if ok and name:
                url, ok = QInputDialog.getText(self, "Add Search Engine", 
                    "Search URL (use %s as query placeholder):")
                if ok and url:
                    if "%s" not in url:
                        QMessageBox.warning(self, "Invalid URL", 
                            "Search URL must contain '%s' as query placeholder")
                        return
                    try:
                        self.add_custom_engine(name, url)
                        self.search_engine_combo.setCurrentText(name)
                    except ValueError as e:
                        QMessageBox.warning(self, "Invalid URL", str(e))
                        self.search_engine_combo.setCurrentText(self.settings.get("search_engine", "Google"))

class SearchUpHome(QWidget):
    def do_search(self):
        from urllib.parse import quote, quote_plus
        text = self.search_input.text().strip()
        if not text:
            return

        # Check if input is a URL
        if ("." in text and " " not in text) or text.startswith("http"):
            if not text.startswith("http"):
                text = "https://" + text
            url = text
        else:
            try:
                # Load search engines
                search_engines_path = os.path.join(get_base_path(), "search_engines.json")
                with open(search_engines_path, 'r') as f:
                    search_engines = json.load(f)

                # Get current engine
                engine_name = self.browser.settings.get("search_engine", "Google")
                search_url = None

                # Look up the search URL
                for section in ["default", "custom"]:
                    if engine_name in search_engines[section]:
                        search_url = search_engines[section][engine_name]["url"]
                        break

                if not search_url:
                    # Fallback to Google
                    search_url = search_engines["default"]["Google"]["url"]

                # Use quote_plus to properly handle spaces and special characters
                quoted_text = quote_plus(text)
                url = search_url.replace("%s", quoted_text)

            except Exception as e:
                print(f"Error using search engine: {e}")
                url = f"https://www.google.com/search?q={quote_plus(text)}"

        self.browser.replace_home_with_webview(url)

    def __init__(self, browser, parent=None):
        super().__init__(parent)
        self.browser = browser
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignCenter)

        # Browser title
        title = QLabel("KMco. SearchUp")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 32px; font-weight: bold; margin-bottom: 24px;")
        layout.addWidget(title)

        # Search container
        search_container = QWidget()
        search_layout = QHBoxLayout(search_container)
        search_layout.setContentsMargins(0, 0, 0, 0)
        
        # Favicon label
        self.favicon_label = QLabel()
        self.favicon_label.setFixedSize(24, 24)  # Make favicon bigger
        self.favicon_label.setStyleSheet("""
            QLabel {
                background: transparent;
                padding: 4px;
            }
        """)
        search_layout.addWidget(self.favicon_label)
        
        # Add some spacing between favicon and search input
        search_layout.addSpacing(8)

        # Search bar
        self.search_input = QLineEdit()
        self.update_search_placeholder()  # Set initial placeholder
        self.search_input.setMinimumWidth(350)
        self.search_input.returnPressed.connect(self.do_search)
        search_layout.addWidget(self.search_input)

        layout.addWidget(search_container)

        # Search button
        self.search_btn = QPushButton("Search")
        self.search_btn.clicked.connect(self.do_search)
        layout.addWidget(self.search_btn)

        # Spacer
        layout.addItem(QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding))

        self.setLayout(layout)
        self.update_search_engine_info()

    def update_search_placeholder(self):
        """Update search bar placeholder based on current search engine"""
        engine_name = self.browser.settings.get("search_engine", "Google")
        self.search_input.setPlaceholderText(f"Search with {engine_name} or Type URL")

    def update_search_engine_info(self):
        """Update favicon and placeholder for current search engine"""
        engine_name = self.browser.settings.get("search_engine", "Google")
        
        # Update placeholder
        self.update_search_placeholder()
        
        # Update favicon
        try:
            search_engines_path = os.path.join(get_base_path(), "search_engines.json")
            with open(search_engines_path, 'r') as f:
                search_engines = json.load(f)

            # Get favicon URL from search engines config
            favicon_url = None
            for section in ["default", "custom"]:
                if engine_name in search_engines[section]:
                    favicon_url = search_engines[section][engine_name].get("favicon_url")
                    break

            if favicon_url:
                # Create web view to download favicon
                self.favicon_view = QWebEngineView()  # Keep reference
                self.favicon_view.setUrl(QUrl(favicon_url))
                self.favicon_view.loadFinished.connect(self._on_favicon_loaded)

        except Exception as e:
            print(f"Error loading favicon: {e}")

    def _on_favicon_loaded(self, ok):
        """Handle favicon loading completion"""
        if ok:
            icon = self.favicon_view.page().icon()
            if not icon.isNull():
                pixmap = icon.pixmap(24, 24)  # Larger favicon
                self.favicon_label.setPixmap(pixmap)

class ThemedProgressBar(QProgressBar):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMaximumHeight(3)
        self.setTextVisible(False)

    def setValue(self, value):
        if not self.isVisible() and value > 0 and value < 100:
            self.show()
        if value >= 100:
            self.hide()
        super().setValue(value)

class Browser(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowFlag(Qt.FramelessWindowHint)
        self.setWindowTitle("KMco. SearchUp")
        self.setGeometry(100, 100, 800, 600)
        self.base_path = get_base_path()
        self.settings = self.load_settings()
        self._load_icons()  # Add icon loading
        self.theme_manager = ThemeManager()
        self.setup_web_settings()
        self.tabs = QTabWidget()
        self.setup_window_controls()
        self.style_tabs()
        self.add_new_tab()
        self.tabs.currentChanged.connect(self.on_tab_changed)
        # Apply initial theme
        self.apply_theme(self.settings.get("theme", "Default Dark"))

    def _load_icons(self):
        """Load icons from icons.json"""
        icons_path = os.path.join(self.base_path, 'icons.json')
        try:
            with open(icons_path, 'r') as f:
                self.icons = json.load(f)
        except Exception as e:
            print(f"Error loading icons: {e}")
            self.icons = {}

    def apply_theme(self, theme_name):
        """Apply theme to all widgets"""
        try:
            styles = self.theme_manager.get_theme_styles(theme_name)
            if not styles:
                print("No styles returned from theme manager")
                return

            # Apply main window style
            self.setStyleSheet(styles.get("main_window", ""))
            
            # Apply tab styles
            self.tabs.setStyleSheet(styles.get("tab_widget", ""))
            
            # Apply button styles to all buttons
            button_style = styles.get("buttons", "")
            for btn in self.findChildren(QPushButton):
                btn.setStyleSheet(button_style)
            
            # Apply to SearchUpHome widgets if present
            for i in range(self.tabs.count()):
                widget = self.tabs.widget(i)
                if isinstance(widget, SearchUpHome):
                    widget.search_input.setStyleSheet(styles.get("url_bar", ""))
                    widget.search_btn.setStyleSheet(button_style)
            
            # Apply progress bar style
            for i in range(self.tabs.count()):
                widget = self.tabs.widget(i)
                if isinstance(widget, QWebEngineView):
                    progress_bar = widget.findChild(ThemedProgressBar)
                    if progress_bar:
                        progress_bar.setStyleSheet(styles.get("progress_bar", ""))
                    
        except Exception as e:
            print(f"Error applying theme: {e}")

    def setup_web_settings(self):
        settings = QWebEngineSettings.globalSettings()
        settings.setAttribute(QWebEngineSettings.PlaybackRequiresUserGesture, False)
        settings.setAttribute(QWebEngineSettings.JavascriptEnabled, True)
        settings.setAttribute(QWebEngineSettings.AutoLoadImages, True)
        settings.setAttribute(QWebEngineSettings.PluginsEnabled, True)
        settings.setAttribute(QWebEngineSettings.LocalStorageEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebRTCPublicInterfacesOnly, True)
        settings.setAttribute(QWebEngineSettings.DnsPrefetchEnabled, True)
        settings.setAttribute(QWebEngineSettings.ScrollAnimatorEnabled, True)
        profile = QWebEngineProfile.defaultProfile()
        profile.setPersistentCookiesPolicy(QWebEngineProfile.AllowPersistentCookies)
        profile.setPersistentStoragePath("./browser_data")
        profile.setCachePath("./browser_data/cache")
        profile.setHttpCacheType(QWebEngineProfile.DiskHttpCache)
        profile.setHttpAcceptLanguage("en-US,en;q=0.9")
        profile.setHttpUserAgent(profile.httpUserAgent() + " SearchUpBrowser/1.0")

    def setup_window_controls(self):
        self.title_bar = QWidget()
        title_layout = QHBoxLayout()
        title_layout.setContentsMargins(10, 5, 10, 5)
        title_label = QLabel("KMco. SearchUp")

        minimize_btn = QPushButton()
        maximize_btn = QPushButton()
        close_btn = QPushButton()
        settings_btn = QPushButton()

        # Set fixed sizes and icons for control buttons
        for btn, icon_key in [
            (minimize_btn, "minimize_icon"),
            (maximize_btn, "maximize_icon"),
            (close_btn, "close_icon"),
            (settings_btn, "settings_icon")
        ]:
            btn.setFixedSize(30, 30)
            icon_path = os.path.join(self.base_path, self.icons.get(icon_key, ""))
            if os.path.exists(icon_path):
                btn.setIcon(QIcon(icon_path))
                btn.setIconSize(QSize(16, 16))

        # Set object names for styling
        minimize_btn.setObjectName("minimize_btn")
        maximize_btn.setObjectName("maximize_btn")
        close_btn.setObjectName("close_btn")
        settings_btn.setObjectName("settings_btn")

        minimize_btn.clicked.connect(self.showMinimized)
        maximize_btn.clicked.connect(self.toggle_maximize)
        close_btn.clicked.connect(self.close)
        settings_btn.clicked.connect(self.show_settings)

        title_layout.addWidget(title_label)
        title_layout.addStretch()
        title_layout.addWidget(settings_btn)
        title_layout.addWidget(minimize_btn)
        title_layout.addWidget(maximize_btn)
        title_layout.addWidget(close_btn)

        self.title_bar.setLayout(title_layout)

        main_layout = QVBoxLayout()
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.title_bar)
        main_layout.addWidget(self.tabs)
        central_widget = QWidget()
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)

    def toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and not self.isMaximized():
            self.drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and not self.isMaximized():
            self.move(event.globalPos() - self.drag_pos)
            event.accept()

    def style_tabs(self):
        self.tabs.setMovable(True)
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        # Fix: ensure new_tab_btn stays connected to a function that always adds a new tab
        if hasattr(self, 'new_tab_btn'):
            self.new_tab_btn.deleteLater()
        self.new_tab_btn = QPushButton()
        self.new_tab_btn.clicked.connect(lambda: self.add_new_tab())
        self.new_tab_btn.setObjectName("new_tab_btn")
        self.new_tab_btn.setFixedSize(30, 30)
        
        # Add new tab icon
        icon_path = os.path.join(self.base_path, self.icons.get("new_tab_icon", ""))
        if os.path.exists(icon_path):
            self.new_tab_btn.setIcon(QIcon(icon_path))
            self.new_tab_btn.setIconSize(QSize(16, 16))
        
        self.tabs.setCornerWidget(self.new_tab_btn, Qt.TopLeftCorner)

    def add_new_tab(self, url=None, label="New Tab"):
        # Always use homepage from settings, default to "searchup:home"
        if url is None:
            homepage = self.settings.get("homepage", "searchup:home")
            url = QUrl(homepage)
        # If the tab count is 0, always add a new tab
        if self.tabs.count() == 0:
            self._add_tab_widget(url, label)
            return
        # If the current tab is not empty, add a new tab
        self._add_tab_widget(url, label)

    def _add_tab_widget(self, url, label):
        if isinstance(url, QUrl):
            url_str = url.toString()
        else:
            url_str = str(url)

        if url_str == "searchup:home":
            home_widget = SearchUpHome(self)
            # Apply theme to the new home widget
            styles = self.theme_manager.get_theme_styles(self.settings.get("theme", "Default Dark"))
            if styles:
                home_widget.search_input.setStyleSheet(styles.get("url_bar", ""))
                home_widget.search_btn.setStyleSheet(styles.get("buttons", ""))
            i = self.tabs.addTab(home_widget, label)
            self.tabs.setCurrentIndex(i)
        else:
            # Create container and layout
            container = QWidget()
            layout = QVBoxLayout(container)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)

            # Create and set up progress bar
            progress = ThemedProgressBar(container)
            layout.addWidget(progress)
            # Apply theme to progress bar
            styles = self.theme_manager.get_theme_styles(self.settings.get("theme", "Default Dark"))
            if styles:
                progress.setStyleSheet(styles.get("progress_bar", ""))
            
            # Create and set up web view
            browser = QWebEngineView(container)
            layout.addWidget(browser)

            # Update tab icon when favicon changes
            browser.page().iconChanged.connect(
                lambda icon, b=browser, idx=i: self.tabs.setTabIcon(
                    self.tabs.indexOf(b), icon
                )
            )

            # Handle link clicks with target="_blank"
            browser.createWindow = lambda _type: self._handle_new_window()

            # Connect progress signals
            browser.loadProgress.connect(progress.setValue)
            browser.loadStarted.connect(lambda: progress.setValue(0))
            browser.loadFinished.connect(lambda: progress.setValue(100))

            # Load URL and add to tabs
            browser.setUrl(QUrl(url_str))
            i = self.tabs.addTab(container, label)
            self.tabs.setCurrentIndex(i)

            # Connect URL and title update signals
            browser.urlChanged.connect(lambda qurl, b=browser: self.update_tab_title(b))
            browser.loadFinished.connect(lambda _, i=i, b=browser: 
                self.tabs.setTabText(i, b.page().title()))

    def replace_home_with_webview(self, url):
        """Replace the current tab (if it's home) with a web view loading the given url."""
        i = self.tabs.currentIndex()
        
        # Create container and layout
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Create and set up progress bar
        progress = ThemedProgressBar(container)
        layout.addWidget(progress)
        # Apply theme to progress bar
        styles = self.theme_manager.get_theme_styles(self.settings.get("theme", "Default Dark"))
        if styles:
            progress.setStyleSheet(styles.get("progress_bar", ""))
        
        # Create and set up web view
        browser = QWebEngineView(container)
        layout.addWidget(browser)

        # Update tab icon when favicon changes
        browser.page().iconChanged.connect(
            lambda icon, b=browser, idx=i: self.tabs.setTabIcon(
                self.tabs.indexOf(b), icon
            )
        )

        # Handle link clicks with target="_blank"
        browser.createWindow = lambda _type: self._handle_new_window()

        # Connect progress signals
        browser.loadProgress.connect(progress.setValue)
        browser.loadStarted.connect(lambda: progress.setValue(0))
        browser.loadFinished.connect(lambda: progress.setValue(100))

        # Load URL and update tab
        browser.setUrl(QUrl(url))
        self.tabs.removeTab(i)
        self.tabs.insertTab(i, container, "New Tab")
        self.tabs.setCurrentIndex(i)

        # Connect URL and title update signals
        browser.urlChanged.connect(lambda qurl, b=browser: self.update_tab_title(b))
        browser.loadFinished.connect(lambda _, idx=i, b=browser: 
            self.tabs.setTabText(idx, b.page().title()))

    def _handle_new_window(self):
        """Handle opening links in new window/tab"""
        new_view = QWebEngineView()
        i = self.tabs.addTab(new_view, "New Tab")
        self.tabs.setCurrentIndex(i)
        return new_view

    def update_tab_title(self, browser):
        i = self.tabs.indexOf(browser)
        if i != -1:
            self.tabs.setTabText(i, browser.page().title())

    def close_tab(self, i):
        if self.tabs.count() > 1:
            self.tabs.removeTab(i)

    def load_settings(self):
        settings_path = os.path.join(self.base_path, "settings.json")
        if os.path.exists(settings_path):
            with open(settings_path, "r") as f:
                return json.load(f)
        return {}

    def show_settings(self):
        dialog = SettingsDialog(self.settings, self.theme_manager, self)
        dialog.exec_()

    def on_tab_changed(self, i):
        tab = self.tabs.widget(i)
        if (tab):
            tab.setFocus()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    font_family = load_custom_font()
    if (font_family):
        app.setFont(QFont(font_family))
    browser = Browser()
    browser.show()
    sys.exit(app.exec_())
