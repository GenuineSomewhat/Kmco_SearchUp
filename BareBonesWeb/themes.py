import os
import json
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QListWidget, QPushButton)
from PyQt5.QtCore import pyqtSignal

class ThemeManager:
    def __init__(self):
        self.current_theme = None
        self._ensure_themes_dir()
        self._load_icons()
        
    def _ensure_themes_dir(self):
        """Ensure themes directory exists"""
        themes_dir = os.path.join(os.path.dirname(__file__), 'themes')
        if not os.path.exists(themes_dir):
            os.makedirs(themes_dir)

    def _load_icons(self):
        """Load icon paths from icons.json"""
        try:
            icons_path = os.path.join(os.path.dirname(__file__), 'icons.json')
            with open(icons_path, 'r') as f:
                self.icons = json.load(f)
        except Exception as e:
            print(f"Error loading icons: {e}")
            self.icons = {}
            
    def get_theme_styles(self, theme_name):
        """Get CSS styles for the specified theme"""
        # Strip .sup extension if present
        theme_name = theme_name.replace('.sup', '')
        theme_file = f"{theme_name.lower().replace(' ', '_')}.sup"
        theme_path = os.path.join(os.path.dirname(__file__), 'themes', theme_file)
        
        try:
            with open(theme_path, 'r') as f:
                self.current_theme = json.load(f)
        except Exception as e:
            print(f"Error loading theme {theme_file}: {e}")
            # Return default styles if theme loading fails
            return self._get_default_styles()
            
        if not self.current_theme or "dark" not in self.current_theme:
            return self._get_default_styles()
            
        colors = self.current_theme["dark"]
        return self._build_styles(colors)

    def _get_default_styles(self):
        """Get default theme styles"""
        default_colors = {
            "background": "#1e1e1e",
            "secondary_background": "#2d2d2d",
            "text": "#ffffff",
            "accent": "#0078d7",
            "hover_background": "#3d3d3d",
            "icon": "#ffffff"
        }
        return self._build_styles(default_colors)
        
    def _build_styles(self, colors):
        """Build style dictionary from colors"""
        # Get button rounding settings
        button_rounding = colors.get("button_rounding", {
            "radius": "4px",
            "url_bar_radius": "25px",
            "window_controls_radius": "4px"
        })

        styles = {
            "main_window": f"""
                QMainWindow {{
                    background-color: {colors.get("background", "#1e1e1e")};
                    color: {colors.get("text", "#ffffff")};
                }}
            """,
            "tab_widget": f"""
                QTabWidget {{
                    background: {colors.get("background", "#1e1e1e")};
                }}
                QTabWidget::pane {{
                    border: none;
                }}
                QTabBar::tab {{
                    background: {colors.get("secondary_background", "#2d2d2d")};
                    color: {colors.get("text", "#ffffff")};
                    padding: 8px 15px;
                    border: none;
                    border-radius: 4px;
                }}
                QTabBar::tab:selected {{
                    background: {colors.get("hover_background", "#3d3d3d")};
                }}
            """,
            "url_bar": f"""
                QLineEdit {{
                    padding: 15px;
                    font-size: 20px;
                    border: 2px solid {colors.get("secondary_background", "#2d2d2d")};
                    border-radius: {button_rounding.get("url_bar_radius", "25px")};
                    background-color: {colors.get("secondary_background", "#2d2d2d")};
                    color: {colors.get("text", "#ffffff")};
                }}
            """,
            "buttons": f"""
                QPushButton {{
                    padding: 10px;
                    background-color: {colors.get("secondary_background", "#2d2d2d")};
                    color: {colors.get("text", "#ffffff")};
                    border: none;
                    border-radius: {button_rounding.get("radius", "4px")};
                }}
                QPushButton:hover {{
                    background-color: {colors.get("hover_background", "#3d3d3d")};
                }}
            """,
            "progress_bar": f"""
                QProgressBar {{
                    border: none;
                    background: {colors.get("progress_bar", {}).get("background", "transparent")};
                    min-height: {colors.get("progress_bar", {}).get("height", "3px")};
                    max-height: {colors.get("progress_bar", {}).get("height", "3px")};
                }}
                QProgressBar::chunk {{
                    background: {colors.get("progress_bar", {}).get("progress", "#0078d7")};
                }}
            """
        }
        
        # Add icon styles with window control button rounding
        icon_styles = {
            "minimize_btn": f"""
                QPushButton {{
                    image: url({self.icons.get("minimize_icon", "")});
                    background-color: {colors.get("secondary_background")};
                    border-radius: {button_rounding.get("window_controls_radius", "4px")};
                }}
            """,
            "maximize_btn": f"""
                QPushButton {{
                    image: url({self.icons.get("maximize_icon", "")});
                    background-color: {colors.get("secondary_background")};
                    border-radius: {button_rounding.get("window_controls_radius", "4px")};
                }}
            """,
            "close_btn": f"""
                QPushButton {{
                    image: url({self.icons.get("close_icon", "")});
                    background-color: {colors.get("secondary_background")};
                    border-radius: {button_rounding.get("window_controls_radius", "4px")};
                }}
                QPushButton:hover {{
                    image: url({self.icons.get("close_hover_icon", "")});
                }}
            """,
            "settings_btn": f"""
                QPushButton {{
                    image: url({self.icons.get("settings_icon", "")});
                    background-color: {colors.get("secondary_background")};
                }}
            """,
            "new_tab_btn": f"""
                QPushButton {{
                    image: url({self.icons.get("new_tab_icon", "")});
                    background-color: {colors.get("secondary_background")};
                }}
            """
        }
        
        styles.update(icon_styles)
        return styles

class ThemeManagerDialog(QDialog):
    themeChanged = pyqtSignal(str)
    
    def __init__(self, theme_manager, current_theme, parent=None):
        super().__init__(parent)
        self.theme_manager = theme_manager
        self.setWindowTitle("Theme Manager")
        self.setFixedSize(400, 500)
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout()
        
        # Theme list
        self.theme_list = QListWidget()
        self.load_theme_files()
        layout.addWidget(self.theme_list)
        
        # Apply button
        apply_btn = QPushButton("Apply Theme")
        apply_btn.clicked.connect(self.apply_theme)
        layout.addWidget(apply_btn)
        
        self.setLayout(layout)

    def load_theme_files(self):
        """Load available .sup theme files"""
        themes_dir = os.path.join(os.path.dirname(__file__), 'themes')
        if not os.path.exists(themes_dir):
            os.makedirs(themes_dir)
            
        self.theme_list.clear()
        for file in os.listdir(themes_dir):
            if file.endswith('.sup'):
                self.theme_list.addItem(file)
    
    def apply_theme(self):
        selected = self.theme_list.currentItem()
        if not selected:
            return
            
        try:
            theme_name = selected.text()
            self.themeChanged.emit(theme_name)
            self.accept()
        except Exception as e:
            print(f"Error applying theme: {e}")
            return
