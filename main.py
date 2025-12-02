"""
Scientific Calculator - Modern Dark Glass Design
Single-file, complete, and cleaned-up PyQt5 implementation.
Run: python scientific_calculator.py
Requirements: PyQt5
    pip install pyqt5

Features:
 - Safe expression evaluator (supports numbers, + - * / ^, parentheses)
 - Scientific functions: sin, cos, tan, asin, acos, atan, log10, ln, exp, sqrt, abs, factorial
 - Constants: pi, e
 - Percent (interpreted as divide-by-100 when appended to a number)
 - Reciprocal (1/x), power, sign toggle, backspace, CE, C
 - Radians/Degrees toggle
 - History list (last 10 entries)
 - Modern dark glass UI with rounded corners, shadows and categorized button colors
 - Right-to-left tooltips/help text in Persian (فارسی)

Notes:
 - This program intentionally avoids using Python's eval() on raw user text. It uses ast parsing
   and an allowlist of AST nodes and function names for safety.
 - The UI is built in this file so you don't need external ui/ or logic/ folders.
"""

import sys
import math
import ast
from functools import partial
from typing import Any

from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton, QLineEdit, QListWidget, QFrame,
    QVBoxLayout, QHBoxLayout, QLabel, QSizePolicy, QGridLayout, QCheckBox, QTextEdit
)
from PyQt5.QtCore import Qt, QPoint
from PyQt5.QtGui import QFont, QKeyEvent, QColor, QPalette
from PyQt5.QtWidgets import QGraphicsDropShadowEffect


# ---------------- SafeEvaluator ----------------
class SafeEvaluator(ast.NodeVisitor):
    """AST-based safe evaluator for arithmetic and selected math functions."""

    # permitted node types
    ALLOWED_NODES = {
        ast.Expression, ast.BinOp, ast.UnaryOp, ast.Num, ast.Constant,
        ast.Call, ast.Name, ast.Load, ast.Subscript,
        ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.Mod,
        ast.USub, ast.UAdd, ast.Tuple, ast.List, ast.Dict,
        ast.LShift, ast.RShift, ast.BitOr, ast.BitAnd, ast.FloorDiv
    }

    # mapping of allowed functions
    MATH_FUNCS = {
        'sin': math.sin,
        'cos': math.cos,
        'tan': math.tan,
        'asin': math.asin,
        'acos': math.acos,
        'atan': math.atan,
        'log': lambda x: math.log10(x),  # log -> base-10
        'ln': math.log,  # natural log
        'exp': math.exp,
        'sqrt': math.sqrt,
        'abs': abs,
        'factorial': math.factorial,
    }

    # constants
    CONSTANTS = {'pi': math.pi, 'e': math.e}

    def __init__(self, angle_in_radians: bool = True):
        self.angle_in_radians = angle_in_radians

    def evaluate(self, expression: str) -> Any:
        """Prepare expression and evaluate safely."""
        # Normalize some calculator-friendly symbols
        expr = expression.replace('×', '*').replace('÷', '/').replace('^', '**')
        expr = expr.replace('−', '-')  # unicode minus
        # handle percent after a number or closing paren: '50%' -> '(50/100)'
        expr = self._replace_percent(expr)

        # parse
        try:
            node = ast.parse(expr, mode='eval')
        except SyntaxError as e:
            raise ValueError('Syntax error')

        return self.visit(node.body)

    def _replace_percent(self, s: str) -> str:
        # simple state machine to replace occurrences of number% with (number/100)
        out = ''
        i = 0
        while i < len(s):
            if s[i] == '%':
                # find previous token - but simplest: replace '%' with '/100' and if necessary add parentheses
                out += '/100'
                i += 1
            else:
                out += s[i]
                i += 1
        return out

    def visit(self, node):
        node_type = type(node)
        if node_type not in self.ALLOWED_NODES:
            raise ValueError(f'Unsupported expression: {node_type}')
        return super().visit(node)

    def visit_BinOp(self, node: ast.BinOp):
        left = self.visit(node.left)
        right = self.visit(node.right)
        if isinstance(node.op, ast.Add):
            return left + right
        elif isinstance(node.op, ast.Sub):
            return left - right
        elif isinstance(node.op, ast.Mult):
            return left * right
        elif isinstance(node.op, ast.Div):
            return left / right
        elif isinstance(node.op, ast.Pow):
            return left ** right
        elif isinstance(node.op, ast.Mod):
            return left % right
        elif isinstance(node.op, ast.FloorDiv):
            return left // right
        else:
            raise ValueError('Unsupported binary operator')

    def visit_UnaryOp(self, node: ast.UnaryOp):
        operand = self.visit(node.operand)
        if isinstance(node.op, ast.UAdd):
            return +operand
        elif isinstance(node.op, ast.USub):
            return -operand
        else:
            raise ValueError('Unsupported unary operator')

    def visit_Num(self, node: ast.Num):
        return node.n

    def visit_Constant(self, node: ast.Constant):
        if isinstance(node.value, (int, float, complex)):
            return node.value
        else:
            raise ValueError('Unsupported constant type')

    def visit_Name(self, node: ast.Name):
        if node.id in self.CONSTANTS:
            return self.CONSTANTS[node.id]
        raise ValueError(f'Unknown name: {node.id}')

    def visit_Call(self, node: ast.Call):
        # Only allow simple function calls like sin(x)
        if not isinstance(node.func, ast.Name):
            raise ValueError('Only simple function calls allowed')
        func_name = node.func.id
        if func_name not in self.MATH_FUNCS:
            raise ValueError(f'Function {func_name} is not allowed')

        # evaluate args
        args = [self.visit(a) for a in node.args]
        if func_name in ('sin', 'cos', 'tan', 'asin', 'acos', 'atan'):
            if len(args) != 1:
                raise ValueError('Trig functions take exactly one argument')
            arg = args[0]
            # convert degrees to radians if necessary for input functions
            if not self.angle_in_radians and func_name in ('sin', 'cos', 'tan'):
                arg = math.radians(arg)
            if func_name == 'sin':
                return math.sin(arg)
            if func_name == 'cos':
                return math.cos(arg)
            if func_name == 'tan':
                return math.tan(arg)
            if func_name == 'asin':
                res = math.asin(arg)
                return res if self.angle_in_radians else math.degrees(res)
            if func_name == 'acos':
                res = math.acos(arg)
                return res if self.angle_in_radians else math.degrees(res)
            if func_name == 'atan':
                res = math.atan(arg)
                return res if self.angle_in_radians else math.degrees(res)

        # factorial must be integer and non-negative
        if func_name == 'factorial':
            if len(args) != 1:
                raise ValueError('factorial takes one argument')
            n = args[0]
            if not (isinstance(n, int) or (isinstance(n, float) and n.is_integer())):
                raise ValueError('factorial only defined for integers')
            n_int = int(n)
            if n_int < 0:
                raise ValueError('factorial only defined for non-negative integers')
            return math.factorial(n_int)

        # other allowed functions (log, ln, exp, sqrt, abs)
        func = self.MATH_FUNCS[func_name]
        return func(*args)


# ---------------- Calculator UI ----------------
class CalculatorApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Scientific Calculator - Dark Glass')
        self.setFixedSize(820, 920)
        # Frameless + translucent for glass effect
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)

        # State
        self.current_expression = ''
        self.is_new = False
        self.is_radians = True
        self.evaluator = SafeEvaluator(angle_in_radians=self.is_radians)

        # Build UI
        self._build_ui()
        self._apply_styles()
        self._connect_signals()

        # initial display
        self._update_display()

    def _append_parenthesis(self, par: str):
        # مدیریت خودکار باز و بسته شدن پرانتزها
        if par == '(':
            self.current_expression += '('
        elif par == ')':
            # فقط اگر تعداد پرانتزهای باز بیشتر از بسته باشد اضافه شود
            if self.current_expression.count('(') > self.current_expression.count(')'):
                self.current_expression += ')'
            else:
                # اگر بسته اضافه شود و باز نداشته باشیم، خودکار باز اضافه کن
                self.current_expression = '(' + self.current_expression + ')'
        self._update_display()

    def _calculate(self):
        if not self.current_expression:
            return
        try:
            # تکمیل پرانتزهای باز
            open_par = self.current_expression.count('(')
            close_par = self.current_expression.count(')')
            if open_par > close_par:
                self.current_expression += ')' * (open_par - close_par)

            # تبدیل نمادها به Python
            expr = self.current_expression.replace('×', '*').replace('÷', '/').replace('−', '-')
            expr = expr.replace('^', '**')
            expr = expr.replace('%', '/100')

            result = self.evaluator.evaluate(expr)

            # فرمت نتیجه
            if isinstance(result, float) and result.is_integer():
                result = int(result)

            # بروزرسانی تاریخچه
            history_item = f"{self.current_expression} = {result}"
            self.historyList.addItem(history_item)
            while self.historyList.count() > 10:
                self.historyList.takeItem(0)

            self.current_expression = str(result)
            self.is_new = True
            self._update_display()
        except ZeroDivisionError:
            self.current_expression = 'Division by 0'
            self.is_new = True
            self._update_display()
        except Exception as e:
            self.current_expression = 'Error'
            self.is_new = True
            self._update_display()

    def _on_button_clicked(self, text: str):
        try:
            if text in '0123456789':
                self._append_number(text)
            elif text in ['+', '−', '×', '÷', '^']:
                self._append_operator(text)
            elif text == '.':
                self._append_decimal()
            elif text == '=':
                self._calculate()
            elif text == 'C':
                self._clear_all()
            elif text == 'CE':
                self._clear_entry()
            elif text == '⌫':
                self._backspace()
            elif text == '±':
                self._toggle_sign()
            elif text in ['(', ')']:
                self._append_parenthesis(text)
            elif text in ['sin', 'cos', 'tan', 'asin', 'acos', 'atan', 'log', 'ln', 'exp', '√', 'n!']:
                self._append_function(text)
            elif text == 'x²':
                self._append_power(2)
            elif text == 'x^y':
                self._append_operator('^')
            elif text == 'π':
                self._append_constant('pi')
            elif text == 'e':
                self._append_constant('e')
            else:
                pass
        except Exception:
            self.current_expression = 'Error'
            self._update_display()

    def keyPressEvent(self, event: QKeyEvent):
        key = event.key()
        text = event.text()
        try:
            if key >= Qt.Key_0 and key <= Qt.Key_9:
                self._append_number(text)
            elif key in (Qt.Key_Plus,):
                self._append_operator('+')
            elif key in (Qt.Key_Minus,):
                self._append_operator('−')
            elif key == Qt.Key_Asterisk:
                self._append_operator('×')
            elif key == Qt.Key_Slash:
                self._append_operator('÷')
            elif key in (Qt.Key_Return, Qt.Key_Enter):
                self._calculate()
            elif key == Qt.Key_Backspace:
                self._backspace()
            elif key == Qt.Key_Escape:
                self._clear_all()
            elif key == Qt.Key_Delete:
                self._clear_entry()
            elif text == '.':
                self._append_decimal()
            elif text in '()':
                self._append_parenthesis(text)
            elif text == '%':
                self.current_expression += '%'
                self._update_display()
            else:
                super().keyPressEvent(event)
        except Exception:
            self.current_expression = 'Error'
            self._update_display()

    def _build_ui(self):
        # Root layout
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(12, 12, 12, 12)

        # Main frame with rounded background
        self.frame = QFrame()
        self.frame.setObjectName('frame')
        frame_layout = QVBoxLayout(self.frame)
        frame_layout.setContentsMargins(18, 18, 18, 18)
        frame_layout.setSpacing(10)

        # Top bar (title + controls)
        top_bar = QHBoxLayout()
        title = QLabel('\U0001F4C8  Scientific Calculator')
        title.setObjectName('titleLabel')
        title.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        title.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        title.setFont(QFont('Segoe UI', 12, QFont.Bold))

        # Close / minimize buttons
        self.btn_min = QPushButton('\u2013')
        self.btn_min.setFixedSize(36, 28)
        self.btn_min.setObjectName('btn_min')
        self.btn_close = QPushButton('✕')
        self.btn_close.setFixedSize(36, 28)
        self.btn_close.setObjectName('btn_close')

        top_bar.addWidget(title)
        top_bar.addWidget(self.btn_min)
        top_bar.addWidget(self.btn_close)

        frame_layout.addLayout(top_bar)

        # Display
        self.display = QLineEdit()
        self.display.setObjectName('display')
        self.display.setReadOnly(True)
        self.display.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.display.setFont(QFont('Consolas', 28, QFont.Bold))
        self.display.setMinimumHeight(100)
        frame_layout.addWidget(self.display)

        # Secondary row: rad/deg toggle, help, history
        sec_row = QHBoxLayout()
        self.btn_rad = QPushButton('RAD')
        self.btn_rad.setCheckable(True)
        self.btn_rad.setChecked(True)
        self.btn_rad.setObjectName('btn_rad')
        self.btn_help = QPushButton('Help')
        self.btn_help.setObjectName('btn_help')

        sec_row.addWidget(self.btn_rad)
        sec_row.addWidget(self.btn_help)
        sec_row.addStretch()

        # History
        self.historyList = QListWidget()
        self.historyList.setObjectName('historyList')
        self.historyList.setMaximumHeight(110)
        sec_row.addWidget(self.historyList)

        frame_layout.addLayout(sec_row)

        # Main grid of buttons
        grid = QGridLayout()
        grid.setSpacing(6)

        # Button text layout - rows of lists
        buttons = [
            ['C', 'CE', '⌫', '÷'],
            ['7', '8', '9', '×'],
            ['4', '5', '6', '−'],
            ['1', '2', '3', '+'],
            ['±', '0', '.', '='],
        ]

        # Additional scientific buttons on the right column
        sci_buttons = [
            ['sin', 'cos', 'tan'],
            ['asin', 'acos', 'atan'],
            ['log', 'ln', 'exp'],
            ['√', 'x²', 'x^y'],
            ['π', 'e', 'n!'],
        ]

        # Create buttons
        self._btns = {}

        for r, row in enumerate(buttons):
            for c, txt in enumerate(row):
                btn = QPushButton(txt)
                btn.setObjectName(f'btn_{txt}')
                btn.setMinimumSize(72, 60)
                grid.addWidget(btn, r, c)
                self._btns[txt] = btn

        # Place scientific buttons in column 4..6
        for r, row in enumerate(sci_buttons):
            for c, txt in enumerate(row):
                col = 4 + c
                btn = QPushButton(txt)
                btn.setObjectName(f'btn_{txt}')
                btn.setMinimumSize(68, 50)
                grid.addWidget(btn, r, col)
                self._btns[txt] = btn

        frame_layout.addLayout(grid)

        # Help panel (collapsible)
        self.helpPanel = QFrame()
        self.helpPanel.setObjectName('helpPanel')
        self.helpPanel.setVisible(False)
        help_layout = QVBoxLayout(self.helpPanel)
        help_layout.setContentsMargins(12, 12, 12, 12)
        help_text = QTextEdit()
        help_text.setReadOnly(True)
        help_text.setObjectName('helpText')
        help_text.setHtml(self._help_text_html())
        help_layout.addWidget(help_text)
        frame_layout.addWidget(self.helpPanel)

        root_layout.addWidget(self.frame)

    def _help_text_html(self) -> str:
        # Persian help text with explanations
        return (
            "<h3>راهنمای ماشین حساب علمی</h3>"
        )

    def _apply_styles(self):
        # Shadow effects
        sh = QGraphicsDropShadowEffect(self)
        sh.setBlurRadius(20)
        sh.setOffset(0, 6)
        sh.setColor(QColor(0, 0, 0, 160))
        self.frame.setGraphicsEffect(sh)

        # StyleSheet with categorized button colors and glass effect
        style = '''
        QWidget#frame{background:rgba(12,12,18,0.92);border-radius:18px;border:1px solid rgba(120,120,170,0.12)}
        #display{background:rgba(0,0,0,0.6);color:#ffffff;border:2px solid rgba(100,130,255,0.18);border-radius:12px;padding:12px}
        QLabel#titleLabel{color:#dce7ff}

        /* Numeric buttons - indigo */
        QPushButton#btn_0,QPushButton#btn_1,QPushButton#btn_2,QPushButton#btn_3,QPushButton#btn_4,
        QPushButton#btn_5,QPushButton#btn_6,QPushButton#btn_7,QPushButton#btn_8,QPushButton#btn_9{
            background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #4a148c, stop:1 #311b92);
            color: white;border-radius:10px;border:1px solid rgba(120,100,255,0.12);font-size:18px;font-weight:bold}
        QPushButton#btn_0:hover{border:1px solid rgba(255,255,255,0.16)}

        /* Basic operators - golden */
        QPushButton#btn_+,QPushButton#btn_−,QPushButton#btn_×,QPushButton#btn_÷{
            background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #ffd700, stop:1 #ffa500);
            color:#222;border-radius:10px;font-weight:bold;font-size:18px}

        /* Equals green */
        QPushButton#btn_={background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #00c853, stop:1 #009624);color:#fff;border-radius:10px;font-size:18px}

        /* Scientific - light blue */
        QPushButton#btn_sin,QPushButton#btn_cos,QPushButton#btn_tan,QPushButton#btn_asin,QPushButton#btn_acos,QPushButton#btn_atan,
        QPushButton#btn_log,QPushButton#btn_ln,QPushButton#btn_exp,QPushButton#btn_√{
            background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #4fc3f7, stop:1 #29b6f6);
            color:#111;border-radius:8px;font-weight:bold}

        /* Specials - light purple */
        QPushButton#btn_π,QPushButton#btn_e,QPushButton#btn_n!{background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #ce93d8, stop:1 #ba68c8);color:#111;border-radius:8px}

        /* Controls - teal */
        QPushButton#btn_C,QPushButton#btn_CE,QPushButton#btn_⌫,QPushButton#btn_±,
        QPushButton#btn_.{background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #80deea, stop:1 #4dd0e1);color:#111;border-radius:8px}

        QPushButton{padding:6px}
        QPushButton#btn_close, QPushButton#btn_min{background:transparent;color:#ccc;border:none}
        QFrame#helpPanel{background:rgba(20,20,30,0.9);border-radius:10px;border:1px solid rgba(100,120,255,0.08);padding:8px}
        QListWidget#historyList{background:transparent;color:#d0d7ff;border:none}
        QTextEdit#helpText{background:transparent;color:#eaf0ff;border:none}
        '''
        self.setStyleSheet(style)

    def _connect_signals(self):
        # connect basic buttons
        for txt, btn in self._btns.items():
            btn.clicked.connect(partial(self._on_button_clicked, txt))

        self.btn_close.clicked.connect(self.close)
        self.btn_min.clicked.connect(self.showMinimized)
        self.btn_help.clicked.connect(self._toggle_help)
        self.btn_rad.clicked.connect(self._toggle_angle_mode)
        self.display.returnPressed.connect(self._calculate)
        self.historyList.itemDoubleClicked.connect(self._on_history_double_click)

    # ---------------- UI Actions ----------------


    def _append_number(self, num: str):
        if self.is_new:
            self.current_expression = ''
            self.is_new = False
        self.current_expression += num
        self._update_display()

    def _append_operator(self, op: str):
        if self.is_new:
            self.is_new = False
        if not self.current_expression:
            # prevent leading binary operator (except -)
            if op == '−':
                self.current_expression = '-'
                self._update_display()
                return
            else:
                return
        # replace last operator if exists
        if self.current_expression[-1] in '+-*/^×÷−':
            self.current_expression = self.current_expression[:-1]
        self.current_expression += op
        self._update_display()

    def _append_decimal(self):
        if self.is_new:
            self.current_expression = ''
            self.is_new = False
        # avoid duplicate decimals in current number (simple heuristic)
        tokens = self._tokenize_number_tail()
        if '.' in tokens:
            return
        if not self.current_expression or self.current_expression[-1] in '+−×÷^()':
            self.current_expression += '0.'
        else:
            self.current_expression += '.'
        self._update_display()

    def _tokenize_number_tail(self) -> str:
        # return the trailing continuous number segment
        s = self.current_expression
        i = len(s) - 1
        num = ''
        while i >= 0 and (s[i].isdigit() or s[i] == '.'):
            num = s[i] + num
            i -= 1
        return num

    def _append_function(self, func: str):
        if func == '√':
            fn = 'sqrt'
        elif func == 'n!':
            fn = 'factorial'
        else:
            fn = func
        self.current_expression += f"{fn}("
        self._update_display()

    def _append_constant(self, const: str):
        self.current_expression += const
        self._update_display()

    def _append_power(self, p: int):
        # append **p
        if self.current_expression:
            self.current_expression += f'**{p}'
            self._update_display()



    def _toggle_sign(self):
        if not self.current_expression:
            return
        # apply sign only to the trailing number or whole expression
        # simple approach: if expression starts with '-', remove it; else prepend '-'
        if self.current_expression.startswith('-'):
            self.current_expression = self.current_expression[1:]
        else:
            self.current_expression = '-' + self.current_expression
        self._update_display()

    def _backspace(self):
        if self.current_expression:
            self.current_expression = self.current_expression[:-1]
            self._update_display()

    def _clear_all(self):
        self.current_expression = ''
        self.is_new = False
        self._update_display()

    def _clear_entry(self):
        self.current_expression = ''
        self._update_display()

    def _toggle_help(self):
        self.helpPanel.setVisible(not self.helpPanel.isVisible())

    def _toggle_angle_mode(self):
        self.is_radians = not self.is_radians
        self.btn_rad.setText('RAD' if self.is_radians else 'DEG')
        # update evaluator
        self.evaluator.angle_in_radians = self.is_radians

    def _on_history_double_click(self, item):
        # load expression from history
        text = item.text().split('=')[0].strip()
        self.current_expression = text
        self._update_display()

    # ---------------- Evaluation ----------------


    # ---------------- Misc ----------------
    def _update_display(self):
        self.display.setText(self.current_expression or '0')

    # Dragging window
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton:
            self.move(event.globalPos() - self.drag_pos)
            event.accept()

    # Keyboard input



# ---------------- main ----------------

def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')

    # Dark palette
    dark = QPalette()
    dark.setColor(QPalette.Window, QColor(18, 18, 26))
    dark.setColor(QPalette.WindowText, Qt.white)
    dark.setColor(QPalette.Base, QColor(10, 10, 18))
    dark.setColor(QPalette.AlternateBase, QColor(30, 30, 38))
    dark.setColor(QPalette.ToolTipBase, Qt.white)
    dark.setColor(QPalette.ToolTipText, Qt.white)
    dark.setColor(QPalette.Text, Qt.white)
    dark.setColor(QPalette.Button, QColor(40, 40, 50))
    dark.setColor(QPalette.ButtonText, Qt.white)
    dark.setColor(QPalette.BrightText, Qt.red)
    dark.setColor(QPalette.Link, QColor(100, 150, 255))
    app.setPalette(dark)

    win = CalculatorApp()
    win.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
