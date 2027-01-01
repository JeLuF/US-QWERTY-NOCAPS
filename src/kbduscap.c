/* US QWERTY with Caps Lock as an extra character modifier - Windows keyboard layout DLL.
 * The character tables are generated from layout.toml into chars.h by build.py.
 * The structures below mirror kbd.h from the Windows SDK, so no SDK is needed. */

typedef unsigned char  BYTE;
typedef unsigned short USHORT;
typedef unsigned int   DWORD;
typedef unsigned short WCHAR;          /* build with 16-bit wchar_t (Windows targets) */
typedef unsigned long long U64;

/* Layout DLLs for SysWOW64 are 32-bit files whose tables hold 64-bit pointers. */
#ifdef BUILD_WOW6432
#define PTR(T) union { T *p; U64 pad; }
#else
#define PTR(T) T *
#endif

#define KBDEXT     0x100
#define KBDMULTIVK 0x200
#define KBDSPECIAL 0x400
#define KBDNUMPAD  0x800
#define KBDSHIFT 1
#define KBDCTRL  2
#define KBDALT   4
#define KBDKANA  8
#define KBDROYA  16
#define SHFT_INVALID 0x0F
#define CAPLOK   1
#define NONE     0xF000                /* WCH_NONE */
#define DEAD     0xF001                /* WCH_DEAD: the character is in the next row */
#define LGTR     0xF002                /* WCH_LGTR: see aLigature */
#define KBD_VERSION 1

typedef struct { BYTE Vk, ModBits; } VK_TO_BIT;
typedef struct { PTR(VK_TO_BIT) pVkToBit; USHORT wMaxModBits; BYTE ModNumber[26]; } MODIFIERS;
typedef struct { BYTE VirtualKey, Attributes; WCHAR wch[10]; } VK_TO_WCHARS10;
typedef struct { PTR(VK_TO_WCHARS10) pVkToWchars; BYTE nModifications, cbSize; } VK_TO_WCHAR_TABLE;
typedef struct { BYTE vsc; PTR(WCHAR) pwsz; } VSC_LPWSTR;
typedef struct { BYTE Vsc; USHORT Vk; } VSC_VK;
typedef struct { USHORT ch, accent; WCHAR wchComposed; USHORT uFlags; } DEADKEY;
typedef struct { BYTE VirtualKey; USHORT ModificationNumber; WCHAR wch[2]; } LIGATURE2;
typedef struct { PTR(WCHAR) p; } NAME;
typedef struct {
    PTR(MODIFIERS) pCharModifiers;
    PTR(VK_TO_WCHAR_TABLE) pVkToWcharTable;
    PTR(DEADKEY) pDeadKey;
    PTR(VSC_LPWSTR) pKeyNames;
    PTR(VSC_LPWSTR) pKeyNamesExt;
    PTR(NAME) pKeyNamesDead;
    PTR(USHORT) pusVSCtoVK;
    BYTE bMaxVSCtoVK;
    PTR(VSC_VK) pVSCtoVK_E0;
    PTR(VSC_VK) pVSCtoVK_E1;
    DWORD fLocaleFlags;
    BYTE nLgMax, cbLgEntry;
    PTR(LIGATURE2) pLigature;
    DWORD dwType, dwSubType;
} KBDTABLES;

/* ---- Scan code -> virtual key -------------------------------------------------- */
#define NP (KBDSPECIAL | KBDNUMPAD)
static USHORT ausVK[] = {
/*00*/ 0xFF, 0x1B, '1', '2', '3', '4', '5', '6', '7', '8', '9', '0', 0xBD, 0xBB, 0x08, 0x09,
/*10*/ 'Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P', 0xDB, 0xDD, 0x0D, 0xA2, 'A', 'S',
/*20*/ 'D', 'F', 'G', 'H', 'J', 'K', 'L', 0xBA, 0xDE, 0xC0, 0xA0, 0xDC, 'Z', 'X', 'C', 'V',
/*30*/ 'B', 'N', 'M', 0xBC, 0xBE, 0xBF, 0xA1 | KBDEXT, 0x6A | KBDMULTIVK, 0xA4, 0x20,
/*3A*/ 0xDF,                            /* Caps Lock key -> VK_OEM_8 (a held modifier) */
/*3B*/ 0x70, 0x71, 0x72, 0x73, 0x74, 0x75, 0x76, 0x77, 0x78, 0x79,           /* F1-F10 */
/*45*/ 0x90 | KBDEXT | KBDMULTIVK, 0x91 | KBDMULTIVK,             /* Num Lock, Scroll */
/*47*/ 0x24 | NP, 0x26 | NP, 0x21 | NP, 0x6D, 0x25 | NP, 0x0C | NP, 0x27 | NP, 0x6B,
/*4F*/ 0x23 | NP, 0x28 | NP, 0x22 | NP, 0x2D | NP, 0x2E | NP,
/*54*/ 0x2C, 0xFF, 0xE2, 0x7A, 0x7B,                    /* SysRq, -, OEM_102, F11, F12 */
/*59*/ 0x0C, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x2F,
/*64*/ 0x7C, 0x7D, 0x7E, 0x7F, 0x80, 0x81, 0x82, 0x83, 0x84, 0x85, 0x86,    /* F13-F23 */
/*6F*/ 0xFF, 0xFF, 0xFF, 0xFF, 0xC1, 0xFF, 0xFF, 0x87,                /* ABNT_C1, F24 */
/*77*/ 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x09, 0xFF, 0xC2                      /* ABNT_C2 */
};

/* 0x38 is right Alt: VK_OEM_AX, a held modifier (see aVkToBits) */
static VSC_VK aE0VscToVk[] = {
    {0x10, 0xB1 | KBDEXT}, {0x19, 0xB0 | KBDEXT}, {0x1D, 0xA3 | KBDEXT}, {0x20, 0xAD | KBDEXT},
    {0x21, 0xB7 | KBDEXT}, {0x22, 0xB3 | KBDEXT}, {0x24, 0xB2 | KBDEXT}, {0x2E, 0xAE | KBDEXT},
    {0x30, 0xAF | KBDEXT}, {0x32, 0xAC | KBDEXT}, {0x35, 0x6F | KBDEXT}, {0x37, 0x2C | KBDEXT},
    {0x38, 0xE1 | KBDEXT}, {0x47, 0x24 | KBDEXT}, {0x48, 0x26 | KBDEXT}, {0x49, 0x21 | KBDEXT},
    {0x4B, 0x25 | KBDEXT}, {0x4D, 0x27 | KBDEXT}, {0x4F, 0x23 | KBDEXT}, {0x50, 0x28 | KBDEXT},
    {0x51, 0x22 | KBDEXT}, {0x52, 0x2D | KBDEXT}, {0x53, 0x2E | KBDEXT}, {0x5B, 0x5B | KBDEXT},
    {0x5C, 0x5C | KBDEXT}, {0x5D, 0x5D | KBDEXT}, {0x5F, 0x5F | KBDEXT}, {0x65, 0xAA | KBDEXT},
    {0x66, 0xAB | KBDEXT}, {0x67, 0xA8 | KBDEXT}, {0x68, 0xA9 | KBDEXT}, {0x69, 0xA7 | KBDEXT},
    {0x6A, 0xA6 | KBDEXT}, {0x6B, 0xB6 | KBDEXT}, {0x6C, 0xB4 | KBDEXT}, {0x6D, 0xB5 | KBDEXT},
    {0x1C, 0x0D | KBDEXT}, {0x46, 0x03 | KBDEXT}, {0, 0}
};
static VSC_VK aE1VscToVk[] = { {0x1D, 0x13}, {0, 0} };                         /* Pause */

/* ---- Modifiers ----------------------------------------------------------------- */
/* Caps Lock and right Alt are modifiers of their own. Right Alt is not the usual AltGr, which
   Windows treats as Ctrl+Alt, so it cannot trigger the Ctrl+Alt shortcuts of other programs. */
static VK_TO_BIT aVkToBits[] = {
    {0x10, KBDSHIFT}, {0x11, KBDCTRL}, {0x12, KBDALT}, {0xDF, KBDKANA}, {0xE1, KBDROYA}, {0, 0}
};
#define X SHFT_INVALID
static MODIFIERS CharModifiers = {
    { aVkToBits }, 25,
    /* index = Shift 1 + Ctrl 2 + Alt 4 + Caps 8 + AltGr 16;  value = column in chars.h */
    { 0, 1, 2, 3, X, X, X, X,           /* -, Shift, Ctrl, Shift+Ctrl */
      6, 7, X, X, X, X, X, X,           /* Caps, Shift+Caps           */
      4, 5, X, X, X, X, X, X,           /* AltGr, Shift+AltGr         */
      8, 9 }                            /* Caps+AltGr, Shift+Caps+AltGr */
};

/* ---- Characters ---------------------------------------------------------------- */
#include "chars.h"
static VK_TO_WCHAR_TABLE aVkToWcharTable[] = {
    { { aVkToWch }, 10, sizeof(VK_TO_WCHARS10) },
    { { aVkToWchPad }, 10, sizeof(VK_TO_WCHARS10) },            /* number pad comes last */
    { { 0 }, 0, 0 }
};

/* ---- Key names ----------------------------------------------------------------- */
#define N(sc, s) { sc, { (WCHAR *)L##s } }
static VSC_LPWSTR aKeyNames[] = {
    N(0x01, "Esc"), N(0x0E, "Backspace"), N(0x0F, "Tab"), N(0x1C, "Enter"), N(0x1D, "Ctrl"),
    N(0x2A, "Shift"), N(0x36, "Right Shift"), N(0x37, "Num *"), N(0x38, "Alt"),
    N(0x39, "Space"), N(0x3A, "Caps Lock"), N(0x3B, "F1"), N(0x3C, "F2"), N(0x3D, "F3"),
    N(0x3E, "F4"), N(0x3F, "F5"), N(0x40, "F6"), N(0x41, "F7"), N(0x42, "F8"),
    N(0x43, "F9"), N(0x44, "F10"), N(0x45, "Pause"), N(0x46, "Scroll Lock"),
    N(0x47, "Num 7"), N(0x48, "Num 8"), N(0x49, "Num 9"), N(0x4A, "Num -"),
    N(0x4B, "Num 4"), N(0x4C, "Num 5"), N(0x4D, "Num 6"), N(0x4E, "Num +"),
    N(0x4F, "Num 1"), N(0x50, "Num 2"), N(0x51, "Num 3"), N(0x52, "Num 0"),
    N(0x53, "Num Del"), N(0x54, "Sys Req"), N(0x57, "F11"), N(0x58, "F12"), { 0, { 0 } }
};
static VSC_LPWSTR aKeyNamesExt[] = {
    N(0x1C, "Num Enter"), N(0x1D, "Right Ctrl"), N(0x35, "Num /"), N(0x37, "Prnt Scrn"),
    N(0x38, "Right Alt"), N(0x45, "Num Lock"), N(0x46, "Break"), N(0x47, "Home"),
    N(0x48, "Up"), N(0x49, "Page Up"), N(0x4B, "Left"), N(0x4D, "Right"), N(0x4F, "End"),
    N(0x50, "Down"), N(0x51, "Page Down"), N(0x52, "Insert"), N(0x53, "Delete"),
    N(0x5B, "Left Windows"), N(0x5C, "Right Windows"), N(0x5D, "Application"), { 0, { 0 } }
};

/* ---- Main table ---------------------------------------------------------------- */
static KBDTABLES KbdTables = {
    { &CharModifiers }, { aVkToWcharTable }, { aDeadKey }, { aKeyNames }, { aKeyNamesExt }, { aKeyNamesDead },
    { ausVK }, sizeof(ausVK) / sizeof(ausVK[0]), { aE0VscToVk }, { aE1VscToVk },
    KBD_VERSION << 16, 2, sizeof(LIGATURE2), { aLigature }, 4, 0
};

#ifdef BUILD_WOW6432
U64 KbdLayerDescriptor(void) { return (U64)(DWORD)&KbdTables; }
#else
KBDTABLES *KbdLayerDescriptor(void) { return &KbdTables; }
#endif
