# PrepOps Design Tokens

All palette values below were directly eyedropped from the uploaded design reference screenshot (`media_1796805482382_8258f3c0.jpg`).

## Color Palette

| Token | Hex | Sampled Source & Usage |
|---|---|---|
| `navy.950` | `#001522` | Page canvas background |
| `navy.900` | `#072133` | Elevated dark surfaces (derived from canvas) |
| `surface` | `#FFFFFF` | WindowCard and inner Card surface |
| `lime` | `#7ED956` | Donut ring & green window dot; semantic match / safe fill |
| `lime.ink` | `#14532D` | High-contrast text paired with lime surfaces (never lime text on white) |
| `orange` | `#FF7D01` | Top-right solid circle; primary CTA & warning accent |
| `periwinkle` | `#A0BBFE` | Top-right geometric shape; info badges |
| `cream` | `#FFEBD0` | Top-right triangle; soft warm highlight surface |
| `teal` | `#18606E` | Illustration gear/accent; secondary structural accent |
| `danger` | `#FF5754` | Red window dot; scam risk / missing skill / error indicator |
| `dot.yellow` | `#FCDF5D` | Yellow window dot |
| `divider` | `#A7A9A8` | Thin grey header divider inside WindowCard |

## Typography

- **Headings / Address Bars / Badges:** `JetBrains Mono`
- **Body / Form Inputs / Paragraphs:** `Inter`

## Surface & Radius Rules

- **Flat style:** No gradients or heavy drop shadows (`border border-slate-200`).
- **WindowCard:** White browser-window card with `40px` top corners on desktop (`rounded-t-[40px]`), shrinking to `20px` on mobile (`rounded-t-[20px]`), three traffic-light dots (`#FF5754`, `#FCDF5D`, `#7ED956`), monospace address-style title on the right, and a thin `#A7A9A8` divider underneath.
- **Accessibility rule:** Never place `#7ED956` lime text on a white background; always pair lime with `#14532D` or `#001522` text.
- **Hero decoration:** Flat geometric SVG shapes (donut ring, circle, quarter-circle) placed top-right on desktop and hidden on mobile (`hidden md:block`).
