from importlib import import_module

from .. import about
from ..grooming.generator import generate_groom
from ..grooming.models import (
    HAIR_COLOR_PRESETS,
    MAX_FLYAWAY_START,
    MAX_FLYAWAYS,
    GroomDocument,
    GroomSettings,
    HairMaterial,
    Point3,
)
from ..grooming.persistence import load_groom, save_groom
from ..grooming.presets import CATEGORY_PRESETS
from ..grooming.strip_rules import spacing_advice
from .painter_bridge import create_hair_layer, send_alpha_to_painter
from .preview import GroomPreview
from .render import render_alpha, render_strip_alpha

QtCore = import_module("PySide6.QtCore")
QtGui = import_module("PySide6.QtGui")
QtWidgets = import_module("PySide6.QtWidgets")


class HairToolDock(QtWidgets.QWidget):
    settings_changed = QtCore.Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("HairToolDock")
        self.setWindowTitle("Human Hair Tool")

        self.setMinimumWidth(280)
        self.setMinimumHeight(360)

        # Floating Painter docks fall back to the highlight blue without this.
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(
            "#HairToolDock { background-color: #333333; }"
            "#HairToolContent { background: transparent; }"
            "#HairToolStatus { color: #c7c7c7; background-color: #2b2b2b;"
            " border-top: 1px solid #4a4a4a; }"
            "QScrollArea { background: transparent; border: none; }"
        )

        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        scroll.viewport().setAutoFillBackground(False)
        outer.addWidget(scroll, 1)

        content = QtWidgets.QWidget()
        content.setObjectName("HairToolContent")
        scroll.setWidget(content)

        root = QtWidgets.QVBoxLayout(content)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)

        # Pinned below the scrolling controls so messages are never off screen.
        self.status = QtWidgets.QLabel(
            "Ready - set up the hair, then send it to Painter as a brush alpha"
        )
        self.status.setObjectName("HairToolStatus")
        self.status.setWordWrap(True)
        self.status.setTextInteractionFlags(
            QtCore.Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self.status.setContentsMargins(12, 8, 12, 10)
        outer.addWidget(self.status)

        footer = QtWidgets.QHBoxLayout()
        footer.setContentsMargins(12, 2, 12, 8)
        version_label = QtWidgets.QLabel(f"{about.NAME} v{about.VERSION}")
        version_label.setStyleSheet("color: #8a8a8a;")
        self.about_button = QtWidgets.QPushButton("About")
        self.about_button.setFlat(True)
        self.about_button.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.about_button.setStyleSheet(
            "QPushButton { color: #7fb2e5; border: none; padding: 2px 6px; }"
            "QPushButton:hover { color: #a9cdf0; }"
        )
        footer.addWidget(version_label)
        footer.addStretch()
        footer.addWidget(self.about_button)
        outer.addLayout(footer)

        layout = QtWidgets.QFormLayout()
        layout.setFieldGrowthPolicy(
            QtWidgets.QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow
        )
        root.addLayout(layout)

        self.category = QtWidgets.QComboBox()
        self.category.addItems([preset.name for preset in CATEGORY_PRESETS])
        self.category.setToolTip(
            "Applies a starting set of Length, Thickness, Taper, Density "
            "and Style. Adjust anything afterwards."
        )

        self.stamp = QtWidgets.QComboBox()
        self.stamp.addItems(["Tapered lock", "Seamless strip"])
        self.stamp.setToolTip(
            "Tapered lock: freehand dabs. Seamless strip: no taper, for "
            "continuous lines with Painter's Path tool; Length sets how much "
            "of the stamp the hair fills."
        )

        self.curl = QtWidgets.QComboBox()
        self.curl.addItems(["Straight", "Wavy", "Curled"])

        self.strip_info = QtWidgets.QLabel()
        self.strip_info.setWordWrap(True)
        self.strip_info.setStyleSheet("color: #e0c36a;")
        self.strip_info.setVisible(False)

        groom_defaults = GroomSettings()

        self.length = QtWidgets.QDoubleSpinBox()
        self.length.setRange(1.0, 45.0)
        self.length.setValue(groom_defaults.length)

        self.thickness = QtWidgets.QDoubleSpinBox()
        self.thickness.setRange(0.1, 5.0)
        self.thickness.setSingleStep(0.1)
        self.thickness.setValue(groom_defaults.thickness)

        self.taper = QtWidgets.QDoubleSpinBox()
        self.taper.setRange(0.0, 1.0)
        self.taper.setSingleStep(0.05)
        self.taper.setValue(groom_defaults.taper)

        self.density = QtWidgets.QSpinBox()
        self.density.setRange(1, 40)
        self.density.setValue(groom_defaults.density)

        self.flyaways = QtWidgets.QSpinBox()
        self.flyaways.setRange(0, MAX_FLYAWAYS)
        self.flyaways.setValue(groom_defaults.flyaways)
        self.flyaways.setToolTip("Thin stray strands around the bunch")

        self.flyaway_follow = QtWidgets.QCheckBox("Follow groom settings")
        self.flyaway_follow.setChecked(groom_defaults.flyaway_follow)
        self.flyaway_follow.setToolTip(
            "On: flyaways scale with the strands. Off: set them yourself."
        )

        self.flyaway_length = QtWidgets.QDoubleSpinBox()
        self.flyaway_length.setRange(1.0, 45.0)
        self.flyaway_length.setValue(groom_defaults.flyaway_length)

        self.flyaway_thickness = QtWidgets.QDoubleSpinBox()
        self.flyaway_thickness.setRange(0.05, 5.0)
        self.flyaway_thickness.setSingleStep(0.05)
        self.flyaway_thickness.setValue(groom_defaults.flyaway_thickness)

        self.flyaway_spread = QtWidgets.QSpinBox()
        self.flyaway_spread.setRange(0, 90)
        self.flyaway_spread.setSuffix(" deg")
        self.flyaway_spread.setValue(int(groom_defaults.flyaway_spread))
        self.flyaway_spread.setToolTip("How far flyaways stray from the bunch")

        self.flyaway_taper = QtWidgets.QDoubleSpinBox()
        self.flyaway_taper.setRange(0.0, 1.0)
        self.flyaway_taper.setSingleStep(0.05)
        self.flyaway_taper.setValue(groom_defaults.flyaway_taper)

        self.flyaway_start = QtWidgets.QSpinBox()
        self.flyaway_start.setRange(0, int(MAX_FLYAWAY_START * 100))
        self.flyaway_start.setSuffix(" %")
        self.flyaway_start.setValue(int(groom_defaults.flyaway_start * 100))
        self.flyaway_start.setToolTip(
            "0 starts flyaways at the root; higher lets them start up the "
            "strand"
        )

        self.flyaway_split = QtWidgets.QSpinBox()
        self.flyaway_split.setRange(0, 100)
        self.flyaway_split.setSuffix(" %")
        self.flyaway_split.setValue(int(groom_defaults.flyaway_split * 100))
        self.flyaway_split.setToolTip(
            "Share of flyaways whose tips fork into finer branches"
        )

        self.flyaway_broken = QtWidgets.QSpinBox()
        self.flyaway_broken.setRange(0, 100)
        self.flyaway_broken.setSuffix(" %")
        self.flyaway_broken.setValue(int(groom_defaults.flyaway_broken * 100))
        self.flyaway_broken.setToolTip(
            "Share of flyaways that are snapped: shorter, with a blunt "
            "end and a kink. Snapped hairs never split."
        )

        defaults = HairMaterial()
        self.hair_color = defaults.color
        self.color_presets = QtWidgets.QComboBox()
        self.color_presets.addItem("Choose a preset...")
        for preset_name, preset_hex in HAIR_COLOR_PRESETS:
            self.color_presets.addItem(self._swatch(preset_hex), preset_name)
        self.color_button = QtWidgets.QPushButton()
        self._show_color()
        self.shine = self._percent_box(defaults.shine)
        self.dryness = self._percent_box(defaults.dryness)
        self.height_depth = self._percent_box(defaults.height_depth)
        self.height_depth.setToolTip(
            "Height depth; Painter derives the normal map from it"
        )

        self.use_base_color = QtWidgets.QCheckBox("Color")
        self.use_roughness = QtWidgets.QCheckBox("Roughness")
        self.use_height = QtWidgets.QCheckBox("Height")
        channel_row = QtWidgets.QHBoxLayout()
        for box in (self.use_base_color, self.use_roughness, self.use_height):
            box.setChecked(True)
            channel_row.addWidget(box)

        layout.addRow("Category", self.category)
        layout.addRow("Stamp", self.stamp)
        layout.addRow(self.strip_info)
        layout.addRow("Style", self.curl)
        layout.addRow("Length", self.length)
        layout.addRow("Thickness", self.thickness)
        layout.addRow("Taper", self.taper)
        layout.addRow("Density", self.density)
        layout.addRow("Flyaways", self.flyaways)
        layout.addRow("Flyaway options", self.flyaway_follow)
        layout.addRow("Flyaway length", self.flyaway_length)
        layout.addRow("Flyaway thickness", self.flyaway_thickness)
        layout.addRow("Flyaway taper", self.flyaway_taper)
        layout.addRow("Flyaway split ends", self.flyaway_split)
        layout.addRow("Flyaway broken", self.flyaway_broken)
        layout.addRow("Flyaway start", self.flyaway_start)
        layout.addRow("Flyaway spread", self.flyaway_spread)
        layout.addRow("Color preset", self.color_presets)
        layout.addRow("Hair color", self.color_button)
        layout.addRow("Shine", self.shine)
        layout.addRow("Dryness", self.dryness)
        layout.addRow("Height / Normal", self.height_depth)
        layout.addRow("Channels", channel_row)

        self.flip_alpha = QtWidgets.QCheckBox("Flip alpha (root at top)")
        self.flip_alpha.setChecked(True)
        layout.addRow("Alpha", self.flip_alpha)

        self.preview = GroomPreview()
        root.addWidget(self.preview, 1)

        self.generate_button = QtWidgets.QPushButton("Generate Preview")
        self.send_button = QtWidgets.QPushButton("Send Brush Alpha to Painter")
        self.layer_button = QtWidgets.QPushButton(
            "Create Hair Layer in Painter"
        )
        self.save_button = QtWidgets.QPushButton("Save Groom")
        self.load_button = QtWidgets.QPushButton("Load Groom")
        self.reset_button = QtWidgets.QPushButton("Reset Groom")

        root.addWidget(self.generate_button)
        root.addWidget(self.send_button)
        root.addWidget(self.layer_button)
        root.addWidget(self.save_button)
        root.addWidget(self.load_button)
        root.addWidget(self.reset_button)

        self.document = GroomDocument()
        self.generate_button.clicked.connect(self.generate_preview)
        self.send_button.clicked.connect(self.send_alpha)
        self.layer_button.clicked.connect(self.create_layer)
        self.color_button.clicked.connect(self.pick_color)
        self.color_presets.currentIndexChanged.connect(self._apply_preset)
        self.save_button.clicked.connect(self.save_document)
        self.load_button.clicked.connect(self.load_document)
        self.reset_button.clicked.connect(self.reset_groom)
        self.about_button.clicked.connect(self.show_about)

        for control in (
            self.category,
            self.curl,
            self.length,
            self.thickness,
            self.taper,
            self.density,
            self.flyaways,
            self.flyaway_length,
            self.flyaway_thickness,
            self.flyaway_taper,
            self.flyaway_start,
            self.flyaway_split,
            self.flyaway_broken,
            self.flyaway_spread,
            self.shine,
            self.dryness,
            self.height_depth,
        ):
            control.setMinimumHeight(24)

        self.category.currentIndexChanged.connect(self._apply_category)
        self.curl.currentTextChanged.connect(self.emit_settings)
        self.length.valueChanged.connect(self.emit_settings)
        self.thickness.valueChanged.connect(self.emit_settings)
        self.taper.valueChanged.connect(self.emit_settings)
        self.density.valueChanged.connect(self.emit_settings)
        self.flyaways.valueChanged.connect(self.emit_settings)
        self.flyaway_length.valueChanged.connect(self.emit_settings)
        self.flyaway_thickness.valueChanged.connect(self.emit_settings)
        self.flyaway_taper.valueChanged.connect(self.emit_settings)
        self.flyaway_start.valueChanged.connect(self.emit_settings)
        self.flyaway_split.valueChanged.connect(self.emit_settings)
        self.flyaway_broken.valueChanged.connect(self.emit_settings)
        self.flyaway_spread.valueChanged.connect(self.emit_settings)
        self.flyaway_follow.toggled.connect(self._on_flyaway_follow)
        self.settings_changed.connect(self.generate_preview)
        self.stamp.currentIndexChanged.connect(self._apply_stamp)
        self._update_flyaway_controls()
        self.generate_preview()

    @staticmethod
    def _percent_box(value: int) -> QtWidgets.QSpinBox:
        box = QtWidgets.QSpinBox()
        box.setRange(0, 100)
        box.setValue(value)
        return box

    def _show_color(self) -> None:
        self.color_button.setText(self.hair_color.upper())
        self.color_button.setStyleSheet(
            f"QPushButton {{ background-color: {self.hair_color}; "
            "color: #ffffff; border: 1px solid #555555; padding: 4px; }"
        )

    @staticmethod
    def _swatch(color: str) -> QtGui.QIcon:
        pixmap = QtGui.QPixmap(16, 16)
        pixmap.fill(QtGui.QColor(color))
        return QtGui.QIcon(pixmap)

    def _apply_preset(self, index: int) -> None:
        if index <= 0:
            return
        self.hair_color = HAIR_COLOR_PRESETS[index - 1][1]
        self._show_color()

    def pick_color(self) -> None:
        chosen = QtWidgets.QColorDialog.getColor(
            QtGui.QColor(self.hair_color), self, "Hair color"
        )
        if chosen.isValid():
            self.hair_color = chosen.name()
            self._show_color()
            self.color_presets.blockSignals(True)
            self.color_presets.setCurrentIndex(0)
            self.color_presets.blockSignals(False)

    def uses_strip(self) -> bool:
        return self.stamp.currentIndex() == 1

    def _apply_stamp(self, _index: int = 0) -> None:
        strip = self.uses_strip()
        note = "Not used by the seamless strip" if strip else ""
        for control in (self.taper, self.flip_alpha):
            control.setEnabled(not strip)
            control.setToolTip(note)
        self.length.setToolTip(
            "Strip: how much of the stamp the hair fills. A shorter strip "
            "starts closer to your first point but needs a lower Spacing."
            if strip else ""
        )
        self._update_flyaway_controls()
        self.generate_preview()

    def _update_strip_info(self, settings: GroomSettings) -> None:
        strip = self.uses_strip()
        self.strip_info.setVisible(strip)
        if strip:
            advice, achievable = spacing_advice(settings.length)
            self.strip_info.setText(advice)
            self.strip_info.setStyleSheet(
                "color: #e0c36a;" if achievable else "color: #e8895c;"
            )

    def _update_flyaway_controls(self) -> None:
        custom = not self.flyaway_follow.isChecked()
        strip = self.uses_strip()
        self.flyaway_thickness.setEnabled(custom)
        self.flyaway_spread.setEnabled(custom)
        # A strip has no length, taper or start, so those never apply to it.
        self.flyaway_length.setEnabled(custom and not strip)
        self.flyaway_taper.setEnabled(custom and not strip)
        self.flyaway_start.setEnabled(custom and not strip)
        self.flyaway_split.setEnabled(custom and not strip)
        self.flyaway_broken.setEnabled(custom and not strip)

    def _on_flyaway_follow(self, follow: bool) -> None:
        if not follow:
            # Start the custom values from what the flyaways look like now.
            seeds = (
                (self.flyaway_length, self.length.value()),
                (self.flyaway_thickness, self.thickness.value()),
                (self.flyaway_taper, self.taper.value()),
                (self.flyaway_start, 0),
                (self.flyaway_split, 0),
                (self.flyaway_broken, 0),
            )
            for box, value in seeds:
                box.blockSignals(True)
                box.setValue(value)
                box.blockSignals(False)
        self._update_flyaway_controls()
        self.emit_settings()

    def _apply_category(self, index: int) -> None:
        preset = CATEGORY_PRESETS[index]
        values = (
            (self.length, preset.length),
            (self.thickness, preset.thickness),
            (self.taper, preset.taper),
            (self.density, preset.density),
        )
        for box, value in values:
            box.blockSignals(True)
            box.setValue(value)
            box.blockSignals(False)
        self.curl.blockSignals(True)
        self.curl.setCurrentText(preset.curl.title())
        self.curl.blockSignals(False)
        self.status.setText(
            f"{preset.name} preset applied. It's a starting point; adjust "
            "anything you like."
        )
        self.emit_settings()

    def emit_settings(self, _value=None) -> None:
        self.settings_changed.emit(self.current_settings())

    def current_settings(self) -> GroomSettings:
        return GroomSettings(
            length=self.length.value(),
            thickness=self.thickness.value(),
            taper=self.taper.value(),
            density=self.density.value(),
            curl=self.curl.currentText().lower(),
            flyaways=self.flyaways.value(),
            flyaway_follow=self.flyaway_follow.isChecked(),
            flyaway_length=self.flyaway_length.value(),
            flyaway_thickness=self.flyaway_thickness.value(),
            flyaway_spread=float(self.flyaway_spread.value()),
            flyaway_taper=self.flyaway_taper.value(),
            flyaway_start=self.flyaway_start.value() / 100.0,
            flyaway_broken=self.flyaway_broken.value() / 100.0,
            flyaway_split=self.flyaway_split.value() / 100.0,
            direction=Point3(0.0, 1.0, 0.0),
        )

    def current_material(self) -> HairMaterial:
        return HairMaterial(
            color=self.hair_color,
            shine=self.shine.value(),
            dryness=self.dryness.value(),
            height_depth=self.height_depth.value(),
            use_base_color=self.use_base_color.isChecked(),
            use_roughness=self.use_roughness.isChecked(),
            use_height=self.use_height.isChecked(),
        )

    def generate_preview(self, _settings=None) -> None:
        settings = self.current_settings()
        self._update_strip_info(settings)
        if self.uses_strip():
            self.preview.set_strip(render_strip_alpha(settings, size=256))
            return
        self.preview.set_strip(None)
        self.document.curves = generate_groom(Point3(0.0, 0.0, 0.0), settings)
        self.preview.set_document(self.document)

    def send_alpha(self) -> None:
        settings = self.current_settings()
        name = f"Hair {self.category.currentText()} {self.curl.currentText()}"
        try:
            if self.uses_strip():
                image = render_strip_alpha(settings)
                name += " Strip"
            else:
                curves = generate_groom(Point3(0.0, 0.0, 0.0), settings)
                image = render_alpha(curves, flip=self.flip_alpha.isChecked())
            imported = send_alpha_to_painter(image, name)
        except (RuntimeError, OSError, ValueError) as error:
            self.status.setText(f"Could not send alpha: {error}")
            return
        if self.uses_strip():
            advice, _achievable = spacing_advice(settings.length)
            self.status.setText(
                f"Sent '{imported}'. {advice} Set it as the brush Alpha, "
                "turn on Follow Path and drag; Angle fixes its orientation."
            )
            return
        self.status.setText(
            f"Sent '{imported}'. Set it as the brush Alpha, turn on Follow "
            "Path and drag (a click alone paints nothing); Angle fixes its "
            "orientation. Spacing sets how the locks overlap."
        )

    def create_layer(self) -> None:
        name = f"Hair {self.category.currentText()}"
        try:
            applied, skipped = create_hair_layer(self.current_material(), name)
        except (RuntimeError, OSError, ValueError) as error:
            self.status.setText(f"Could not create layer: {error}")
            return
        message = (
            f"Created layer '{name}' with {', '.join(applied)} and a black "
            "mask. Select the mask and paint it with the hair alpha."
        )
        if skipped:
            message += f" Not in this project: {', '.join(skipped)}."
        self.status.setText(message)

    def show_about(self) -> None:
        QtWidgets.QMessageBox.about(
            self,
            f"About {about.NAME}",
            f"<h3>{about.NAME}</h3>"
            f"<p>Version {about.VERSION}</p>"
            f"<p>{about.DESCRIPTION}</p>"
            f"<p>Made by {about.AUTHOR}</p>"
            f"<p>License: {about.LICENSE}</p>",
        )

    def save_document(self) -> None:
        path, _filter = QtWidgets.QFileDialog.getSaveFileName(
            self,
            "Save Human Hair Groom",
            "human_hair_groom.json",
            "Hair Groom (*.json)",
        )
        if path:
            self.document.settings = self.current_settings()
            save_groom(self.document, path)

    def _apply_settings_to_ui(self, settings: GroomSettings) -> None:
        """Apply GroomSettings to all UI controls."""
        controls = (
            self.category, self.stamp, self.curl, self.length, self.thickness,
            self.taper, self.density, self.flyaways, self.shine, self.dryness,
            self.height_depth, self.color_presets, self.flip_alpha,
            self.use_base_color, self.use_roughness, self.use_height,
            self.flyaway_follow, self.flyaway_length, self.flyaway_thickness,
            self.flyaway_spread, self.flyaway_taper, self.flyaway_start,
            self.flyaway_split, self.flyaway_broken,
        )
        for control in controls:
            control.blockSignals(True)
        self.length.setValue(settings.length)
        self.thickness.setValue(settings.thickness)
        self.taper.setValue(settings.taper)
        self.density.setValue(settings.density)
        self.curl.setCurrentText(settings.curl.title())
        self.flyaways.setValue(settings.flyaways)
        self.flyaway_follow.setChecked(settings.flyaway_follow)
        self.flyaway_length.setValue(settings.flyaway_length)
        self.flyaway_thickness.setValue(settings.flyaway_thickness)
        self.flyaway_spread.setValue(int(settings.flyaway_spread))
        self.flyaway_taper.setValue(settings.flyaway_taper)
        self.flyaway_start.setValue(round(settings.flyaway_start * 100))
        self.flyaway_split.setValue(round(settings.flyaway_split * 100))
        self.flyaway_broken.setValue(round(settings.flyaway_broken * 100))
        for control in controls:
            control.blockSignals(False)
        self._update_flyaway_controls()
        self.emit_settings()

    def load_document(self) -> None:
        path, _filter = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "Load Human Hair Groom",
            "",
            "Hair Groom (*.json)",
        )
        if path:
            self.document = load_groom(path)
            self.preview.set_document(self.document)
            if self.document.settings is not None:
                self._apply_settings_to_ui(self.document.settings)

    def reset_groom(self) -> None:
        groom = GroomSettings()
        material = HairMaterial()
        controls = (
            self.category, self.stamp, self.curl, self.length, self.thickness,
            self.taper, self.density, self.flyaways, self.shine, self.dryness,
            self.height_depth, self.color_presets, self.flip_alpha,
            self.use_base_color, self.use_roughness, self.use_height,
            self.flyaway_follow, self.flyaway_length, self.flyaway_thickness,
            self.flyaway_spread, self.flyaway_taper, self.flyaway_start,
            self.flyaway_split, self.flyaway_broken,
        )
        for control in controls:
            control.blockSignals(True)
        self.category.setCurrentIndex(0)
        self.stamp.setCurrentIndex(0)
        self.curl.setCurrentIndex(0)
        self.length.setValue(groom.length)
        self.thickness.setValue(groom.thickness)
        self.taper.setValue(groom.taper)
        self.density.setValue(groom.density)
        self.flyaways.setValue(groom.flyaways)
        self.flyaway_follow.setChecked(groom.flyaway_follow)
        self.flyaway_length.setValue(groom.flyaway_length)
        self.flyaway_thickness.setValue(groom.flyaway_thickness)
        self.flyaway_spread.setValue(int(groom.flyaway_spread))
        self.flyaway_taper.setValue(groom.flyaway_taper)
        self.flyaway_start.setValue(int(groom.flyaway_start * 100))
        self.flyaway_split.setValue(int(groom.flyaway_split * 100))
        self.flyaway_broken.setValue(int(groom.flyaway_broken * 100))
        self.shine.setValue(material.shine)
        self.dryness.setValue(material.dryness)
        self.height_depth.setValue(material.height_depth)
        self.color_presets.setCurrentIndex(0)
        self.flip_alpha.setChecked(True)
        for box in (
            self.use_base_color, self.use_roughness, self.use_height
        ):
            box.setChecked(True)
        for control in controls:
            control.blockSignals(False)

        self.hair_color = material.color
        self._show_color()
        self._apply_stamp()
        self.status.setText("Settings reset to the defaults.")
