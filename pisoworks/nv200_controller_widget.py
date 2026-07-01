from pathlib import Path
from PySide6.QtWidgets import QFrame
from PySide6.QtGui import QPainter, QPixmap, QColor
from PySide6.QtCore import QSize, Signal, QTimer, Qt
import qtass

from pisoworks.ui_nv200_controller_widget import Ui_nv200ControllerWidget
from pisoworks.style_manager import style_manager
import pisoworks.ui_helpers


class Nv200ControllerWidget(QFrame):
    """
    This widget renders an SVG diagram of the NV200 controller with support for high-DPI displays and global opacity.
    It uses an offscreen high-DPI pixmap to avoid blurry rendering when opacity is applied, ensuring sharp visuals
    on all display types.

    Attributes:
        status_message (Signal): Signal emitted with a status message (str) and a timeout (int, ms).

    Args:
        parent (QWidget, optional): The parent widget. Defaults to None.
    """

    status_message = Signal(str, int)  # message text, timeout in ms   
    TIP_WIDGET_MARGIN_PX = 10
    TIP_CLOSE_BUTTON_MARGIN_PX = 4

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_nv200ControllerWidget()
        ui = self.ui
        ui.setupUi(self)
        self.setup_tip_widget()
        self.init_png_background(style_manager.style.is_current_theme_dark())
        self.init_svg_toggle_widgets()
        style_manager.style.dark_mode_changed.connect(self.init_png_background)
        ui.tipClose.clicked.connect(self.handle_tip_widget_close_clicked)


    def setup_tip_widget(self):
        ui = self.ui
        layout = ui.horizontalLayout
        layout.removeWidget(ui.tipClose)

        ui.tipClose.setParent(ui.tipWidget)
        ui.tipClose.raise_()


    def init_svg_toggle_widgets(self):
        """
        Initializes the SVG toggle widgets with paths to the SVG files.

        This method sets up the toggle widgets with the absolute paths to the SVG files 
        for the modsrc and cl toggles. It generates a list of paths for each toggle based 
        on the specified images path.

        Args:
            images_path (Path): The directory path containing the SVG image files.
        """
        images_path = pisoworks.ui_helpers.images_path()
        svg_paths = [ (images_path / f"modsrc_toggle0{i}.svg").resolve() for i in range(1, 5) ]
        self.ui.modsrcToggleWidget.set_svg_paths(svg_paths)
        self.ui.modsrcToggleWidget.setStyleSheet("")

        svg_paths = [ (images_path / f"cl_toggle0{i}.svg").resolve() for i in range(1, 3) ]
        self.ui.clToggleWidget.set_svg_paths(svg_paths)
        self.ui.clToggleWidget.setStyleSheet("")

        svg_paths = [ (images_path / f"hysen_toggle0{i}.svg").resolve() for i in range(0, 2) ]
        self.ui.hysenToggleWidget.set_svg_paths(svg_paths)
        self.ui.hysenToggleWidget.setStyleSheet("")


    def init_png_background(self, dark_theme: bool = False):
        """
        Initializes the PNG background for the controller widget.
        """
        images_path = pisoworks.ui_helpers.images_path()
        if dark_theme:
            image_file = "nv200_controller_structure@2x.png"
        else:
            image_file = "nv200_controller_structure_dark@2x.png"
        png_path = images_path / image_file
        self.setStyleSheet("")
        self.background_pixmap = QPixmap(str(png_path))
        self.update()


    def paintEvent(self, event):
        """
        Paints the PNG image directly onto the widget with global opacity.
        """
        if self.background_pixmap.isNull():
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setOpacity(0.7)

        painter.drawPixmap(0, 0, self.background_pixmap)


    def sizeHint(self):
        """
        Returns the recommended size for the widget.

        This method provides a hint to the layout system about the preferred size of the widget.
        It returns a QSize object with a width and height of 10 pixels each.

        Returns:
            QSize: The recommended size for the widget (10x10 pixels).
        """
        return QSize(10, 10)


    def minimumSizeHint(self):
        return QSize(10, 10)
        

    def display_hysteresis_error(self, show: bool, text: str = ""):
        if not show:
            self.ui.hysCompensationErrorLabel.setVisible(False)
            self.ui.hysCompensationErrorLabel.setToolTip("")
            return
        
        tooltip_text = f"<html><head/><body><p><span style=\" font-weight:700;\">Hysteresis compensation error</span></p><p>{text}</p><p>Using PCF values as fallback.</p></body></html>"
        
        self.display_hys_compensation_error_icon()
        self.ui.hysCompensationErrorLabel.setToolTip(tooltip_text)

    
    def display_hys_compensation_error_icon(self):
        ui = self.ui

        # Get a orange warning icon
        pixmap = pisoworks.ui_helpers.get_icon("warning", fill=False).pixmap(QSize(24, 24))
        tinted_pixmap = QPixmap(pixmap.size())
        tinted_pixmap.setDevicePixelRatio(pixmap.devicePixelRatio())
        tinted_pixmap.fill(Qt.GlobalColor.transparent)

        painter = QPainter(tinted_pixmap)
        painter.drawPixmap(0, 0, pixmap)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
        painter.fillRect(tinted_pixmap.rect(), QColor("#ff9300"))
        painter.end()

        ui.hysCompensationErrorLabel.setPixmap(tinted_pixmap)


    def display_tip(self, show: bool, title: str = "", text: str = ""):
        """
        Displays or hides the tip widget in the controller structure UI.

        Args:
            show (bool): If True, shows the tip widget; if False, hides it.
            title (str): The title of the tip to display (used only if show is True).
            text (str): The text of the tip to display (used only if show is True).
        """
        ui = self.ui
        ui.tipIcon.setPixmap(pisoworks.ui_helpers.get_icon("lightbulb", size=24, fill=True).pixmap(24, 24))

        if show:
            ui.tipHeadline.setText(title)
            ui.tipText.setText(text)
            self.schedule_tip_widget_resize()

        ui.tipWidget.setVisible(show)


    def handle_tip_widget_close_clicked(self):
        """
        Handles the event when the tip widget close button is clicked.
        Hides the tip widget in the controller structure UI.
        """
        self.ui.tipWidget.setVisible(False)


    def anchor_tip_widget(self):
        tip_widget = self.ui.tipWidget
        x_pos = max(self.TIP_WIDGET_MARGIN_PX, self.width() - tip_widget.width() - self.TIP_WIDGET_MARGIN_PX)
        tip_widget.move(x_pos, self.TIP_WIDGET_MARGIN_PX)


    def position_tip_close_button(self):
        ui = self.ui
        button = ui.tipClose
        x_pos = max(
            self.TIP_CLOSE_BUTTON_MARGIN_PX,
            ui.tipWidget.width() - button.width() - self.TIP_CLOSE_BUTTON_MARGIN_PX,
        )
        button.move(x_pos, self.TIP_CLOSE_BUTTON_MARGIN_PX)


    def schedule_tip_widget_resize(self):
        QTimer.singleShot(0, self.apply_pending_tip_widget_resize)


    def apply_pending_tip_widget_resize(self):
        if not self.ui.tipWidget.isVisible():
            return

        self.update_tip_widget_size()
        self.anchor_tip_widget()


    def update_tip_widget_size(self):
        ui = self.ui
        available_width = max(0, self.width() - (2 * self.TIP_WIDGET_MARGIN_PX))
        if available_width > 0:
            ui.tipWidget.setMaximumWidth(available_width)

        ui.tipWidget.adjustSize()
        ui.tipWidget.resize(ui.tipWidget.sizeHint())
        self.position_tip_close_button()


    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_tip_widget_size()
        self.anchor_tip_widget()


    def showEvent(self, event):
        super().showEvent(event)
        self.update_tip_widget_size()
        self.anchor_tip_widget()
        self.apply_pending_tip_widget_resize()
