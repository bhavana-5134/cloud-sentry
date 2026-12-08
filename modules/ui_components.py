"""
Custom CSS styling and enterprise design system components for CloudSentry.
Strict Color Palette:
- Background: Warm Ivory (#F7F5EF)
- Sidebar: Forest Green (#244B3C)
- Primary Accent: Sage Green (#83A68B)
- Cards: White (#FFFFFF)
- Secondary Accent: Terracotta (#C77B62)
- Warning: Muted Amber (#E9A15A)
- Danger: Soft Coral Red (#D97770)
- Text: Charcoal (#303A34)
"""

def get_custom_css():
    return """
    <style>
    /* Global Background and Fonts */
    html, body, [data-testid="stAppViewContainer"] {
        background-color: #F7F5EF !important;
        color: #303A34 !important;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif !important;
    }

    [data-testid="stHeader"] {
        background-color: #F7F5EF !important;
    }

    /* Sidebar Styling */
    [data-testid="stSidebar"] {
        background-color: #244B3C !important;
        color: #FFFFFF !important;
    }

    [data-testid="stSidebar"] * {
        color: #F7F5EF !important;
    }

    [data-testid="stSidebar"] hr {
        border-color: rgba(255, 255, 255, 0.15) !important;
    }

    /* Buttons */
    div.stButton > button:first-child {
        background-color: #244B3C !important;
        color: #FFFFFF !important;
        border: 1px solid #244B3C !important;
        border-radius: 6px !important;
        padding: 0.5rem 1.25rem !important;
        font-weight: 600 !important;
        transition: all 0.2s ease-in-out !important;
    }

    div.stButton > button:first-child:hover {
        background-color: #83A68B !important;
        border-color: #83A68B !important;
        color: #FFFFFF !important;
    }

    /* Secondary / Action Buttons */
    .btn-terracotta {
        background-color: #C77B62 !important;
        color: #FFFFFF !important;
    }

    /* Metric and KPI Card Component */
    .metric-card {
        background-color: #FFFFFF;
        border: 1px solid #E2DED4;
        border-radius: 10px;
        padding: 1.2rem;
        box-shadow: 0 1px 3px rgba(48, 58, 52, 0.05);
        margin-bottom: 1rem;
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    .metric-card:hover {
        box-shadow: 0 4px 10px rgba(48, 58, 52, 0.08);
    }
    .metric-label {
        font-size: 0.85rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #6C7A72;
        margin-bottom: 0.3rem;
    }
    .metric-value {
        font-size: 1.85rem;
        font-weight: 700;
        color: #303A34;
        line-height: 1.2;
    }
    .metric-sub {
        font-size: 0.8rem;
        color: #83A68B;
        margin-top: 0.3rem;
        font-weight: 500;
    }

    /* Status Pills */
    .badge-idle {
        background-color: #D97770;
        color: #FFFFFF;
        padding: 3px 10px;
        border-radius: 12px;
        font-size: 0.78rem;
        font-weight: 600;
        display: inline-block;
    }
    .badge-under {
        background-color: #E9A15A;
        color: #FFFFFF;
        padding: 3px 10px;
        border-radius: 12px;
        font-size: 0.78rem;
        font-weight: 600;
        display: inline-block;
    }
    .badge-normal {
        background-color: #83A68B;
        color: #FFFFFF;
        padding: 3px 10px;
        border-radius: 12px;
        font-size: 0.78rem;
        font-weight: 600;
        display: inline-block;
    }
    .badge-high {
        background-color: #C77B62;
        color: #FFFFFF;
        padding: 3px 10px;
        border-radius: 12px;
        font-size: 0.78rem;
        font-weight: 600;
        display: inline-block;
    }

    /* Enterprise Section Card */
    .section-card {
        background-color: #FFFFFF;
        border: 1px solid #E2DED4;
        border-radius: 10px;
        padding: 1.5rem;
        margin-bottom: 1.5rem;
        box-shadow: 0 1px 3px rgba(48, 58, 52, 0.05);
    }

    /* Banner / Alert Component */
    .info-banner {
        background-color: #EBF1ED;
        border-left: 4px solid #83A68B;
        padding: 0.8rem 1.2rem;
        border-radius: 4px;
        font-size: 0.9rem;
        color: #244B3C;
        margin-bottom: 1rem;
    }
    .warning-banner {
        background-color: #FDF4EB;
        border-left: 4px solid #E9A15A;
        padding: 0.8rem 1.2rem;
        border-radius: 4px;
        font-size: 0.9rem;
        color: #8A521E;
        margin-bottom: 1rem;
    }

    /* Streamlit Input fields */
    .stTextInput > div > div > input, .stSelectbox > div > div > div {
        background-color: #FFFFFF !important;
        color: #303A34 !important;
        border-color: #D2CFC7 !important;
        border-radius: 6px !important;
    }
    </style>
    """

def render_kpi(label: str, value: str, subtext: str = "", delta_color: str = "#83A68B"):
    return f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
        {f'<div class="metric-sub" style="color: {delta_color}">{subtext}</div>' if subtext else ''}
    </div>
    """
