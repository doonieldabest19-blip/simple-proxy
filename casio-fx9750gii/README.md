# Casio fx-9750GII programs: A-level Maths & Physics

15 Casio Basic programs. `g1m/` has the files to transfer, and `src/` has readable listings you can type in by hand.

## Programs

| Name | Subject | What it does |
|---|---|---|
| QUAD | Maths | Quadratic: discriminant, real/complex roots, completed square form a(x+p)²+q, vertex |
| NEWTON | Maths | Newton-Raphson. Shows each xₙ (press EXE for the next one). Edit **FX** first |
| FX | Maths | Holds f(x)→F and f'(x)→D for NEWTON. Edit these two lines for each question |
| TRAPEZ | Maths | Trapezium rule. Shows each x value, you enter y from the table |
| BINEXP | Maths | (a+bx)ⁿ expansion coefficients for any n (including negative/fractional) + validity |
| VECTOR | Maths | 3D vectors: magnitudes, dot product, angle between, cross product |
| TRIANGLE | Maths | SSS / SAS / AAS / SSA (includes the ambiguous case), plus area |
| EXACT | Maths | Turns a decimal into exact form: fractions, surds (√3/2, 2√5/3), π multiples (2π/3), a+b√n forms like (1+√5)/4, and (√6+√2)/4 |
| SERIES | Maths | Arithmetic/geometric: nth term, Sₙ, S∞ |
| SUVAT | Physics | Enter any 3 of s,u,v,a,t. Type **EXP 99** (shows `ᴇ99`) for each unknown |
| PROJ | Physics | Projectile from a height: components, max height, time of flight, range, impact velocity |
| RESIST | Physics | Series/parallel resistors (or capacitors, using the opposite options) |
| UNCERT | Physics | Combined % uncertainty (products/powers) or absolute (sums) |
| DECAY | Physics | Radioactive decay (λ, N(t), time to reach N) and capacitor charge/discharge |
| SHM | Physics | ω, v_max, a_max, speed and acceleration at displacement x |

Notes:
- VECTOR, TRIANGLE and PROJ switch the calculator to **Degrees**. Switch back (SHIFT MENU, SET UP) if you need radians.
- Check exam rules first. Edexcel and OCR allow calculators with programs in most papers, but your exam centre may clear calculator memory. Always show your method: a program gives you the answer but no method marks.

## Transferring to the calculator

1. Install **FA-124** (Casio's free link software for the fx-9750GII/9860GII) and connect the USB cable.
2. On the calculator, open **LINK** from the menu and choose Receive mode.
3. In FA-124, import `g1m/ALL.g1m` (or individual files), then drag the programs to the calculator.
4. The programs show up in **PRGM**.

> ⚠️ The `.g1m` files haven't been tested on a real calculator. The file layout and every command code have been checked against the open-source Cahute project's documentation of Casio's format. If FA-124 rejects a file, or a program shows garbage or a Syntax ERROR, type that program in from `src/` instead (guide below). Tell me which one failed and I'll fix it. To rebuild after editing a listing, run `python3 build.py`.

## Transferring without FA-124 (`send_to_calc.py`)

`send_to_calc.py` is an unofficial replacement for FA-124. It speaks Casio's USB protocol as documented by the open-source Cahute project. It hasn't been tested on a real calculator. It only adds programs and never touches the operating system, so the worst case is an error message.

**1. Install Python.** Get it from python.org. On Windows, tick **"Add python.exe to PATH"** in the installer.

**2. Install the USB libraries.** Open a terminal (Windows: Command Prompt) and run:

```
pip install pyusb libusb-package
```

**3. Windows only: switch the calculator's USB driver with Zadig.**
1. Download Zadig from **zadig.akeo.ie**.
2. Plug in the calculator, open **LINK**, and press **F2 (RECV)**.
3. In Zadig, choose **Options, then List All Devices**. Pick the Casio calculator from the dropdown. It may show as `CESG502`, or check that the USB ID reads `07CF 6101`.
4. Select **WinUSB** as the target driver and click **Replace Driver**.

You only have to do this once. Afterwards, FA-124 won't see the calculator until the driver is changed back.

**4. Send the programs.**
1. On the calculator, open **LINK**, check the cable type is **USB**, and press **F2 (RECV)**.
2. In the terminal, go to this folder and run:

   ```
   python send_to_calc.py g1m/ALL.g1m
   ```

   On Linux, use `sudo python3 ...` if it says "access denied". On a Mac, use `python3`.
3. When it says **Done**, press EXIT on the calculator and open **PRGM**.

**If it fails,** copy the full error message and send it to me. To check the tool runs without a calculator connected, use `python send_to_calc.py g1m/ALL.g1m --dry-run`.

## Typing a program in by hand

MENU, PRGM, F3 (NEW), type the name, EXE. The commands are in the PRGM menu (**SHIFT VARS**):

| Symbol in listing | Where it is |
|---|---|
| `If Then Else IfEnd For To Next` | PRGM, F1 COM |
| `Prog Stop` | PRGM, F2 CTL |
| `⇒` | PRGM, F3 JUMP |
| `?` and `◢` | PRGM, F4 and F5 |
| `ClrText` | PRGM, F6, F1 CLR |
| `Locate` | PRGM, F6, F4 I/O |
| `= ≠ < > ≤ ≥` | PRGM, F6, F3 REL |
| `Or` | OPTN, F6, LOGIC |
| `Abs` | OPTN, NUM |
| `Deg` | SHIFT MENU (SET UP), Angle, F1 Deg |
| `→` | the → key |
| `(-)` | the (−) negative key. **Different from the minus key** |
| `ᴇ` | EXP key (×10ˣ) |
| `"` | ALPHA, then the EXP key |
| `θ` | ALPHA, then ^ |
| a new line | EXE |

## Built-in features (no program needed)

- **Simultaneous equations / polynomials**: MENU → EQUA.
- **Binomial / Normal distributions**: MENU → STAT → F5 DIST (Bpd = P(X=x), Bcd = P(X≤x), Ncd, InvN).
- **Iteration xₙ₊₁ = g(xₙ)**: In RUN, type x₀ and press EXE. Then type g(x) with **Ans** in place of x and keep pressing EXE. Each press feeds the last answer back in, which is exactly what iteration means.
- **Sign-change / tables**: MENU → TABLE, enter f(x), set the range, and look for where the sign flips.
- **Definite integrals & derivatives at a point**: RUN → OPTN → F4 CALC → ∫dx / d/dx. Good for checking answers.
