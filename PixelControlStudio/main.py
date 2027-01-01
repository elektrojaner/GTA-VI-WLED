import json, math, sys, time
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QPointF, QRectF
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QFont
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QGridLayout, QLabel, QPushButton, QFrame, QSlider, QColorDialog, QFileDialog,
    QSpinBox, QComboBox, QSplitter, QMessageBox)

APP_NAME = "PixelControl Studio"

class LEDCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(520, 430)
        self.layout_points = self.default_layout()
        self.colors = [QColor("#272b36") for _ in self.layout_points]
        self.selected = set()
        self.on_select = None
        self.drag_index = None
        self.drag_start = None
        self.drag_positions = {}
        self.setMouseTracking(True)

    @staticmethod
    def default_layout():
        rows = [([0,16,17],.12),([18,15,1],.20),([19,14,2],.28),([20,13,3],.36),
                ([21,4],.44),([22,5],.52),([23,6],.60),([24,12,7],.68),
                ([25,28,11,8],.76),([26,27,29,30,31,32,10,9],.84)]
        pts = []
        for ids, y in rows:
            for k, idx in enumerate(ids):
                pts.append((idx, (k+1)/(len(ids)+1), y))
        for idx in range(33,48):
            pts.append((idx, .12+(idx-33)*.054, .94))
        pts.sort(key=lambda p:p[0])
        pts.append((48, .92, .94))
        pts.sort(key=lambda p:p[0])
        return [(x,y) for _,x,y in pts]

    def set_led_count(self, count):
        count = max(1, min(512, int(count)))
        old_count = len(self.layout_points)
        if count < old_count:
            self.layout_points = self.layout_points[:count]
            self.colors = self.colors[:count]
            self.selected = {i for i in self.selected if i < count}
        elif count > old_count:
            for i in range(old_count, count):
                col = i % 16
                row = i // 16
                self.layout_points.append(((col + 1) / 17, min(.96, .08 + row * .12)))
                self.colors.append(QColor("#272b36"))
        self.update()

    def paintEvent(self, event):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        r = self.rect().adjusted(28,24,-28,-24)
        p.fillRect(self.rect(), QColor("#11141b"))
        p.setPen(QPen(QColor("#252b37"),1,Qt.DotLine))
        for i in range(1,10):
            x=r.left()+r.width()*i/10; p.drawLine(QPointF(x,r.top()),QPointF(x,r.bottom()))
            y=r.top()+r.height()*i/10; p.drawLine(QPointF(r.left(),y),QPointF(r.right(),y))
        p.setPen(QColor("#7e8798")); p.setFont(QFont("Segoe UI",9))
        p.drawText(14,18,f"LED LAYOUT  ·  {len(self.layout_points)} PIXELS")
        for i,(x,y) in enumerate(self.layout_points):
            cx=r.left()+x*r.width(); cy=r.top()+y*r.height()
            p.setPen(QPen(QColor("#e7eaf0") if i in self.selected else QColor("#414958"),2))
            p.setBrush(QBrush(self.colors[i])); p.drawEllipse(QPointF(cx,cy),10,10)
            if i in self.selected:
                p.setPen(QColor("#dce5f5")); p.setFont(QFont("Segoe UI",7,QFont.Bold))
                p.drawText(QRectF(cx-12,cy+12,24,12),Qt.AlignCenter,str(i))
        p.end()

    def mousePressEvent(self,e):
        if e.button() != Qt.LeftButton:
            return
        r=self.rect().adjusted(28,24,-28,-24); best=None; dist=1e9
        for i,(x,y) in enumerate(self.layout_points):
            d=QPointF(r.left()+x*r.width(),r.top()+y*r.height())-e.position()
            dd=d.x()*d.x()+d.y()*d.y()
            if dd<dist: best,dist=i,dd
        if best is not None and dist<30*30:
            if e.modifiers() & Qt.ControlModifier:
                if best in self.selected: self.selected.remove(best)
                else: self.selected.add(best)
            elif best not in self.selected:
                self.selected={best}
            if self.on_select: self.on_select(sorted(self.selected))
            if best in self.selected:
                self.drag_index=best
                self.drag_start=e.position()
                self.drag_positions={i:self.layout_points[i] for i in self.selected}
            self.update()

    def mouseMoveEvent(self,e):
        if self.drag_index is None or self.drag_start is None or not (e.buttons() & Qt.LeftButton):
            return
        r=self.rect().adjusted(28,24,-28,-24)
        if r.width()<=0 or r.height()<=0:
            return
        delta=e.position()-self.drag_start
        dx=delta.x()/r.width(); dy=delta.y()/r.height()
        for i,(ox,oy) in self.drag_positions.items():
            self.layout_points[i]=(max(0.0,min(1.0,ox+dx)),max(0.0,min(1.0,oy+dy)))
        self.update()

    def mouseReleaseEvent(self,e):
        if e.button()==Qt.LeftButton:
            self.drag_index=None
            self.drag_start=None
            self.drag_positions={}

class Timeline(QWidget):
    def __init__(self):
        super().__init__(); self.setMinimumHeight(145); self.setMaximumHeight(175)
        self.position=0; self.duration=8.0
        self.keys=[0,1.5,3.0,4.5,6.0,8.0]
    def paintEvent(self,e):
        p=QPainter(self); p.fillRect(self.rect(),QColor("#151922")); p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QColor("#8b94a5")); p.setFont(QFont("Segoe UI",9)); p.drawText(14,20,"TIMELINE  /  MASTER")
        left=130; right=self.width()-24; width=max(1,right-left); y=66
        p.setPen(QPen(QColor("#394150"),1)); p.drawLine(left,y,right,y)
        for s in range(9):
            x=left+width*s/8; p.drawLine(QPointF(x,y-5),QPointF(x,y+5))
            p.drawText(QRectF(x-10,y+12,25,16),Qt.AlignCenter,f"{s}s")
        tracks=[("PERIMETER","#d38aff"),("WORD REVEAL","#f3f5fa"),("SUNSET FLOW","#f2a04b")]
        for n,(name,col) in enumerate(tracks):
            yy=42+n*32; p.setPen(QColor("#9ca6b7")); p.drawText(12,yy+5,name)
            p.setPen(Qt.NoPen); p.setBrush(QColor(col)); p.setOpacity(.72)
            p.drawRoundedRect(QRectF(left,yy-9,width,18),5,5); p.setOpacity(1)
            for k in self.keys:
                x=left+width*k/self.duration; p.setBrush(QColor("#f4f6fb")); p.drawEllipse(QPointF(x,yy),4,4)
        x=left+width*self.position/self.duration; p.setPen(QPen(QColor("#62d6c5"),2))
        p.drawLine(QPointF(x,28),QPointF(x,130)); p.end()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle(APP_NAME); self.resize(1380,860); self.setMinimumSize(1100,700)
        self.canvas=LEDCanvas(); self.canvas.on_select=self.selection_changed
        self.timeline=Timeline(); self.timer=QTimer(self); self.timer.timeout.connect(self.tick)
        self.playing=False; self.started=0; self.palette=["#8c35d6","#d34caa","#ff7047","#ffc34d","#f7f8ff","#22cbb5","#357be8","#20242e"]
        self._build_ui(); self.apply_demo_frame(0)

    def _build_ui(self):
        self.setStyleSheet('''QMainWindow,QWidget{background:#10131a;color:#e8edf5;font-family:"Segoe UI"} QLabel{color:#cbd3e1} QPushButton,QComboBox,QSpinBox{background:#252b37;border:1px solid #394252;border-radius:6px;padding:7px 10px;color:#edf2fa} QPushButton:hover{background:#343d4d} QFrame#panel{background:#171c25;border:1px solid #2b3340;border-radius:9px} QSlider::groove:horizontal{height:5px;background:#303846;border-radius:2px} QSlider::handle:horizontal{background:#62d6c5;width:13px;margin:-5px 0;border-radius:6px}''')
        root=QWidget(); self.setCentralWidget(root); outer=QVBoxLayout(root); outer.setContentsMargins(14,12,14,12); outer.setSpacing(10)
        top=QHBoxLayout(); title=QLabel('PIXELCONTROL  <span style="color:#62d6c5">STUDIO</span>')
        title.setTextFormat(Qt.RichText); title.setStyleSheet("font-size:20px;font-weight:700;letter-spacing:1px")
        top.addWidget(title); top.addWidget(QLabel("  ·  LED ANIMATION WORKSPACE")); top.addStretch()
        for label,fn in [("New",self.new_project),("Open",self.open_project),("Save",self.save_project),("Export C++",self.export_cpp)]:
            b=QPushButton(label); b.clicked.connect(fn); top.addWidget(b)
        outer.addLayout(top)
        split=QSplitter(Qt.Horizontal); outer.addWidget(split,1)
        left=QFrame(); left.setObjectName("panel"); lv=QVBoxLayout(left); lv.setContentsMargins(12,12,12,12)
        row=QHBoxLayout(); row.addWidget(QLabel("WORKSPACE")); row.addStretch(); row.addWidget(QLabel("49 LEDs  ·  ESP32-C3"))
        lv.addLayout(row); lv.addWidget(self.canvas,1)
        controls=QHBoxLayout(); self.play_btn=QPushButton("▶  Play preview")
        self.play_btn.clicked.connect(self.toggle_play); controls.addWidget(self.play_btn)
        stop=QPushButton("■  Stop"); stop.clicked.connect(self.stop); controls.addWidget(stop)
        controls.addStretch(); controls.addWidget(QLabel("Preview speed"))
        self.speed=QSlider(Qt.Horizontal); self.speed.setRange(25,200); self.speed.setValue(100)
        self.speed.setFixedWidth(120); controls.addWidget(self.speed); lv.addLayout(controls); split.addWidget(left)
        right=QFrame(); right.setObjectName("panel"); right.setMinimumWidth(270); right.setMaximumWidth(330)
        rv=QVBoxLayout(right); rv.setContentsMargins(14,14,14,14); rv.addWidget(QLabel("<b>PROPERTIES</b>"))
        rv.addWidget(self.section_label("LED SETUP"))
        count_row=QHBoxLayout(); count_row.addWidget(QLabel("LED count"))
        self.led_count=QSpinBox(); self.led_count.setRange(1,512); self.led_count.setValue(49)
        self.led_count.setSuffix(" LEDs"); self.led_count.valueChanged.connect(self.change_led_count)
        count_row.addWidget(self.led_count); rv.addLayout(count_row)
        rv.addWidget(QLabel("Added LEDs appear on the canvas and can be moved."))
        self.sel_label=QLabel("No LED selected"); rv.addWidget(self.sel_label)
        self.color_btn=QPushButton("Choose LED color"); self.color_btn.clicked.connect(self.choose_color); rv.addWidget(self.color_btn)
        rv.addWidget(self.section_label("ANIMATION"))
        self.effect=QComboBox(); self.effect.addItems(["Sunset perimeter flow","Color chase","Breathing glow","Sequential reveal","Static color"]); rv.addWidget(self.effect)
        self.duration=QSpinBox(); self.duration.setRange(1,600); self.duration.setValue(8)
        self.duration.valueChanged.connect(self.duration_changed)
        rv.addWidget(QLabel("Duration")); rv.addWidget(self.duration)
        rv.addWidget(self.section_label("COLOR PALETTE"))
        palette=QGridLayout()
        for i,c in enumerate(self.palette):
            b=QPushButton(""); b.setFixedSize(42,32); b.setStyleSheet(f"background:{c};border:1px solid #566071;border-radius:5px")
            b.clicked.connect(lambda checked=False,col=c:self.set_selected_color(col)); palette.addWidget(b,i//4,i%4)
        rv.addLayout(palette); rv.addStretch()
        note=QLabel("Drag LEDs to reposition. Ctrl + click selects multiple LEDs; drag any selected LED to move the group. Save your layout in the project.")
        note.setWordWrap(True); note.setStyleSheet("color:#8792a4;font-size:11px"); rv.addWidget(note)
        split.addWidget(right); split.setSizes([1000,300])
        bottom=QFrame(); bottom.setObjectName("panel"); bv=QVBoxLayout(bottom); bv.setContentsMargins(10,6,10,6)
        bv.addWidget(self.timeline); outer.addWidget(bottom)
        self.statusBar().showMessage("Ready  ·  Untitled  ·  Offline preview")

    def section_label(self,t):
        l=QLabel(t); l.setStyleSheet("font-size:11px;font-weight:700;color:#62d6c5;letter-spacing:1px;margin-top:12px"); return l
    def change_led_count(self, count):
        self.canvas.set_led_count(count)
        self.selection_changed(sorted(self.canvas.selected))
        self.statusBar().showMessage(f"Layout updated · {count} LEDs")

    def selection_changed(self,ids):
        self.sel_label.setText(("Selected LEDs: "+", ".join(map(str,ids))) if ids else "No LED selected")
    def choose_color(self):
        c=QColorDialog.getColor(parent=self)
        if c.isValid(): self.set_selected_color(c.name())
    def set_selected_color(self,col):
        for i in self.canvas.selected: self.canvas.colors[i]=QColor(col)
        self.canvas.update()
    def apply_demo_frame(self,t):
        pal=[QColor(c) for c in self.palette[:4]]; colors=[]
        for i in range(len(self.canvas.colors)):
            if i<33:
                phase=(i/33*2*math.pi-t*1.6)%(2*math.pi); u=(math.sin(phase)+1)/2
                segment=min(2,int(u*3)); f=(u*3-segment)
                a,b=pal[segment],pal[min(3,segment+1)]
                colors.append(QColor(int(a.red()*(1-f)+b.red()*f),int(a.green()*(1-f)+b.green()*f),int(a.blue()*(1-f)+b.blue()*f)))
            else:
                v=int(100+150*(.5+.5*math.sin(t*2))); colors.append(QColor(v,v,v))
        self.canvas.colors=colors; self.canvas.update()
        self.timeline.position=t%max(1,self.timeline.duration); self.timeline.update()
    def toggle_play(self):
        self.playing=not self.playing; self.play_btn.setText("❚❚  Pause preview" if self.playing else "▶  Play preview")
        if self.playing: self.started=time.monotonic(); self.timer.start(33)
        else: self.timer.stop()
    def tick(self):
        elapsed=(time.monotonic()-self.started)*self.speed.value()/100; self.apply_demo_frame(elapsed)
    def stop(self):
        self.timer.stop(); self.playing=False; self.play_btn.setText("▶  Play preview"); self.apply_demo_frame(0)
    def duration_changed(self,value):
        self.timeline.duration=float(value); self.timeline.update()
    def project_data(self):
        return {"format":"pixelcontrol-project","version":1,"name":"Untitled","led_count":len(self.canvas.colors),
                "layout":self.canvas.layout_points,"colors":[c.name() for c in self.canvas.colors],
                "effect":self.effect.currentText(),"duration":self.duration.value()}
    def save_project(self):
        path,_=QFileDialog.getSaveFileName(self,"Save PixelControl project","","PixelControl project (*.pcstudio.json)")
        if path:
            Path(path).write_text(json.dumps(self.project_data(),indent=2),encoding="utf-8")
            self.statusBar().showMessage(f"Saved: {path}")
    def open_project(self):
        path,_=QFileDialog.getOpenFileName(self,"Open PixelControl project","","PixelControl project (*.json)")
        if not path:return
        try:
            d=json.loads(Path(path).read_text(encoding="utf-8")); pts=d["layout"]; cols=d["colors"]
            if len(pts)!=len(cols) or not 1<=len(pts)<=512: raise ValueError("Invalid LED layout")
            self.canvas.layout_points=[(float(x),float(y)) for x,y in pts]
            self.canvas.colors=[QColor(c) for c in cols]; self.canvas.selected.clear(); self.canvas.update()
            self.led_count.blockSignals(True); self.led_count.setValue(len(pts)); self.led_count.blockSignals(False)
            self.effect.setCurrentText(d.get("effect","Sunset perimeter flow"))
            self.duration.setValue(int(d.get("duration",8))); self.statusBar().showMessage(f"Opened: {path}")
        except Exception as ex: QMessageBox.critical(self,"Could not open project",str(ex))
    def new_project(self):
        count=self.led_count.value()
        self.canvas.layout_points=self.canvas.default_layout()[:count]
        self.canvas.colors=[QColor("#272b36") for _ in self.canvas.layout_points]
        self.canvas.set_led_count(count)
        self.canvas.selected.clear(); self.canvas.update(); self.statusBar().showMessage(f"New project · {count} LEDs")
    def export_cpp(self):
        path,_=QFileDialog.getSaveFileName(self,"Export native effect","","C++ source (*.cpp)")
        if not path:return
        rows=", ".join(f"{{{c.red()},{c.green()},{c.blue()}}}" for c in self.canvas.colors)
        src=f"""// PixelControl Studio export
// Layout/color scaffold only; not a flash-ready WLED effect.
#include "wled.h"
static const uint16_t PIXELCONTROL_LED_COUNT = {len(self.canvas.colors)};
static const uint8_t pixelcontrol_colors[][3] = {{{rows}}};
// Native timeline renderer is not included in this prototype.
"""
        Path(path).write_text(src,encoding="utf-8")
        QMessageBox.information(self,"Export complete","C++ layout scaffold exported. It is not yet a flash-ready WLED effect.")

if __name__=="__main__":
    app=QApplication(sys.argv); app.setApplicationName(APP_NAME)
    w=MainWindow(); w.show(); sys.exit(app.exec())
