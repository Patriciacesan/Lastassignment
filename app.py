import base64
import io
from datetime import datetime

import pandas as pd
import streamlit as st
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Image as RLImage,
    Table,
    TableStyle,
)

try:
    from streamlit_js_eval import get_geolocation
except Exception:
    get_geolocation = None

st.set_page_config(page_title="Field Discovery Reporter", layout="centered")

st.title(" Field Discovery Reporter")
st.caption("Mobile-style scientific reporting app for documenting real-world discoveries.")

# -----------------------------
# Helper functions
# -----------------------------
def validate_required_fields(name, title, description, lat, lon, photo_file):
    errors = []
    if not name.strip():
        errors.append("Researcher name is required.")
    if not title.strip():
        errors.append("Discovery title is required.")
    if not description.strip():
        errors.append("Description / notes are required.")
    if lat is None or lon is None:
        errors.append("GPS coordinates are required.")
    if photo_file is None:
        errors.append("A photo is required as visual evidence.")
    return errors


def build_pdf(name, title, description, latitude, longitude, photo_file):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["Title"],
            fontSize=20,
            leading=24,
            textColor=colors.HexColor("#1F4E79"),
            spaceAfter=12,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SectionHeader",
            parent=styles["Heading2"],
            textColor=colors.HexColor("#1F4E79"),
            spaceBefore=12,
            spaceAfter=6,
        )
    )

    story = []
    story.append(Paragraph("Field Discovery Scientific Report", styles["ReportTitle"]))
    story.append(Paragraph(f"Generated on: {datetime.now().strftime('%d %B %Y, %H:%M')}", styles["Normal"]))
    story.append(Spacer(1, 0.4 * cm))

    story.append(Paragraph("1. Discovery Summary", styles["SectionHeader"]))
    data = [
        ["Researcher", name],
        ["Discovery title", title],
        ["Latitude", f"{latitude:.6f}"],
        ["Longitude", f"{longitude:.6f}"],
    ]
    table = Table(data, colWidths=[4 * cm, 11 * cm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#D9EAF7")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.black),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, 0.3 * cm))

    story.append(Paragraph("2. Field Notes", styles["SectionHeader"]))
    safe_description = description.replace("\n", "<br/>")
    story.append(Paragraph(safe_description, styles["BodyText"]))
    story.append(Spacer(1, 0.4 * cm))

    story.append(Paragraph("3. Visual Evidence", styles["SectionHeader"]))
    image = Image.open(photo_file).convert("RGB")
    img_buffer = io.BytesIO()
    image.thumbnail((900, 700))
    image.save(img_buffer, format="JPEG", quality=85)
    img_buffer.seek(0)
    report_img = RLImage(img_buffer, width=13 * cm, height=9 * cm, kind="proportional")
    story.append(report_img)

    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph("4. Location Evidence", styles["SectionHeader"]))
    story.append(Paragraph(f"Coordinates recorded: {latitude:.6f}, {longitude:.6f}", styles["Normal"]))
    story.append(Paragraph("The live app displays these coordinates on an interactive map.", styles["Normal"]))

    doc.build(story)
    buffer.seek(0)
    return buffer


# -----------------------------
# Input form
# -----------------------------
with st.form("discovery_form"):
    st.subheader("1. User Information")
    researcher_name = st.text_input("Name of the researcher *")
    discovery_title = st.text_input("Title of the discovery *")
    notes = st.text_area("Description / notes *", height=140)

    st.subheader("2. GPS Location")
    st.write("Use automatic GPS if available, or manually enter coordinates.")

    lat_default = 41.3874
    lon_default = 2.1686

    manual_lat = st.number_input("Latitude *", value=lat_default, format="%.6f")
    manual_lon = st.number_input("Longitude *", value=lon_default, format="%.6f")

    st.subheader("3. Visual Evidence")
    photo = st.camera_input("Take a photo as evidence *")

    submitted = st.form_submit_button("Validate information")

# Try GPS outside form because JS components should render directly
st.info("Optional: click below to try browser GPS. If it does not work, use the manual fields above.")
if get_geolocation:
    location = get_geolocation()
    if location and "coords" in location:
        manual_lat = float(location["coords"]["latitude"])
        manual_lon = float(location["coords"]["longitude"])
        st.success(f"GPS captured: {manual_lat:.6f}, {manual_lon:.6f}")
else:
    st.warning("Automatic GPS is unavailable until streamlit-js-eval is installed. Manual coordinates still work.")

# -----------------------------
# Map display
# -----------------------------
st.subheader("Location Map")
map_df = pd.DataFrame({"lat": [manual_lat], "lon": [manual_lon]})
# st.map uses an OpenStreetMap-based map and does not require a Mapbox token.
# This avoids the blank-map issue that can happen with pydeck/mapbox styles.
st.map(map_df, latitude="lat", longitude="lon", zoom=12)

# -----------------------------
# PDF generation
# -----------------------------
st.subheader("4. PDF Report Generation")
errors = validate_required_fields(researcher_name, discovery_title, notes, manual_lat, manual_lon, photo)

if errors:
    st.error("Complete all required fields before generating the report:")
    for error in errors:
        st.write(f"- {error}")
else:
    try:
        pdf = build_pdf(researcher_name, discovery_title, notes, manual_lat, manual_lon, photo)
        st.success("Report generated successfully.")
        st.download_button(
            label="Download PDF report",
            data=pdf,
            file_name="field_discovery_report.pdf",
            mime="application/pdf",
        )
    except Exception as exc:
        st.error("The report could not be generated. Please check the inputs and try again.")
        st.exception(exc)
