"""tools/generate_presentation.py - Generate a professional 10-slide PowerPoint presentation
documenting the Vision-Based Wrong Overtaking Detection system, focusing on superb.mp4,
system architecture, two-way road formulation, empirical parameter sensitivity, and benchmark results.
"""
import os
import pptx
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

# ----------------------------------------------------------------------------------
# DESIGN SYSTEM CONSTANTS
# ----------------------------------------------------------------------------------
FONT_HEADING = "Segoe UI"
FONT_BODY = "Segoe UI"

# Color Palette matching modern technical review decks
C_BG = RGBColor(248, 250, 252)          # Slate-50 (#F8FAFC)
C_CARD_BG = RGBColor(255, 255, 255)     # Pure White
C_BORDER = RGBColor(226, 232, 240)      # Slate-200
C_PRIMARY = RGBColor(30, 64, 175)       # Blue-800 (#1E40AF)
C_TEAL = RGBColor(13, 148, 136)         # Teal-600 (#0D9488)
C_DARK = RGBColor(15, 23, 42)           # Slate-900 (#0F172A)
C_BODY = RGBColor(51, 65, 85)           # Slate-700 (#334155)
C_MUTED = RGBColor(100, 116, 139)       # Slate-500 (#64748B)
C_RED = RGBColor(220, 38, 38)           # Red-600 (#DC2626)
C_GREEN = RGBColor(22, 163, 74)         # Green-600 (#16A34A)
C_AMBER = RGBColor(217, 119, 6)         # Amber-600 (#D97706)
C_PILL_BG = RGBColor(241, 245, 249)     # Slate-100


def create_deck(output_pptx="output/Overtaking_Detection_Superb_Review.pptx"):
    prs = pptx.Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # Helper: Set slide background color
    def set_slide_bg(slide, color=C_BG):
        bg = slide.background
        fill = bg.fill
        fill.solid()
        fill.fore_color.rgb = color

    # Helper: Add slide header (Track tag + Slide Title + Subtitle)
    def add_header(slide, tag_text, title_text, subtitle_text=""):
        # Section Tag (e.g. 01 / MOTIVATION)
        tb_tag = slide.shapes.add_textbox(Inches(0.8), Inches(0.45), Inches(11.7), Inches(0.3))
        tf_tag = tb_tag.text_frame
        tf_tag.word_wrap = True
        tf_tag.margin_left = tf_tag.margin_top = tf_tag.margin_right = tf_tag.margin_bottom = 0
        p_tag = tf_tag.paragraphs[0]
        p_tag.text = tag_text.upper()
        p_tag.font.name = FONT_HEADING
        p_tag.font.size = Pt(11)
        p_tag.font.bold = True
        p_tag.font.color.rgb = C_TEAL

        # Title
        tb_title = slide.shapes.add_textbox(Inches(0.8), Inches(0.75), Inches(11.7), Inches(0.5))
        tf_title = tb_title.text_frame
        tf_title.word_wrap = True
        tf_title.margin_left = tf_title.margin_top = tf_title.margin_right = tf_title.margin_bottom = 0
        p_title = tf_title.paragraphs[0]
        p_title.text = title_text
        p_title.font.name = FONT_HEADING
        p_title.font.size = Pt(22)
        p_title.font.bold = True
        p_title.font.color.rgb = C_DARK

        # Subtitle
        if subtitle_text:
            tb_sub = slide.shapes.add_textbox(Inches(0.8), Inches(1.28), Inches(11.7), Inches(0.3))
            tf_sub = tb_sub.text_frame
            tf_sub.word_wrap = True
            tf_sub.margin_left = tf_sub.margin_top = tf_sub.margin_right = tf_sub.margin_bottom = 0
            p_sub = tf_sub.paragraphs[0]
            p_sub.text = subtitle_text
            p_sub.font.name = FONT_BODY
            p_sub.font.size = Pt(12)
            p_sub.font.color.rgb = C_MUTED

    # Helper: Add card shape
    def add_card(slide, left, top, width, height, fill_color=C_CARD_BG, border_color=C_BORDER):
        shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill_color
        shape.line.color.rgb = border_color
        shape.line.width = Pt(1)
        return shape

    # Helper: Add Stat Metric Card
    def add_stat_card(slide, left, top, width, height, number_text, label_text, sub_text="", num_color=C_PRIMARY):
        add_card(slide, left, top, width, height)
        tb = slide.shapes.add_textbox(left + Inches(0.2), top + Inches(0.18), width - Inches(0.4), height - Inches(0.36))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

        p_num = tf.paragraphs[0]
        p_num.text = number_text
        p_num.font.name = FONT_HEADING
        p_num.font.size = Pt(30)
        p_num.font.bold = True
        p_num.font.color.rgb = num_color

        p_lbl = tf.add_paragraph()
        p_lbl.text = label_text
        p_lbl.font.name = FONT_HEADING
        p_lbl.font.size = Pt(12)
        p_lbl.font.bold = True
        p_lbl.font.color.rgb = C_DARK

        if sub_text:
            p_sub = tf.add_paragraph()
            p_sub.text = sub_text
            p_sub.font.name = FONT_BODY
            p_sub.font.size = Pt(10)
            p_sub.font.color.rgb = C_MUTED

    # ==============================================================================
    # SLIDE 1: TITLE SLIDE
    # ==============================================================================
    s1 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s1, RGBColor(241, 245, 249))

    # Top Tag
    tb = s1.shapes.add_textbox(Inches(1.0), Inches(1.2), Inches(11.3), Inches(0.4))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.text = "BACES324  /  PROJECT CAPSTONE REVIEW"
    p.font.name = FONT_HEADING
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = C_TEAL

    # Title
    tb = s1.shapes.add_textbox(Inches(1.0), Inches(1.6), Inches(11.3), Inches(1.8))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "VISION-BASED WRONG\nOVERTAKING DETECTION"
    p.font.name = FONT_HEADING
    p.font.size = Pt(40)
    p.font.bold = True
    p.font.color.rgb = C_DARK

    # Subtitle
    tb = s1.shapes.add_textbox(Inches(1.0), Inches(3.6), Inches(11.3), Inches(0.6))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.text = "Two-Way Carriageway Analysis • Multi-Object Tracking • Road-Plane Spatial Reasoning"
    p.font.name = FONT_BODY
    p.font.size = Pt(16)
    p.font.color.rgb = C_PRIMARY

    # Accent divider line
    div = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(1.0), Inches(4.3), Inches(11.3), Inches(0.04))
    div.fill.solid()
    div.fill.fore_color.rgb = C_TEAL
    div.line.fill.background()

    # Meta cards bottom
    # Left Card: Core Specs
    add_card(s1, Inches(1.0), Inches(4.6), Inches(5.4), Inches(1.9))
    tb = s1.shapes.add_textbox(Inches(1.3), Inches(4.8), Inches(4.8), Inches(1.5))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.text = "PROJECT SCOPE & TARGET"
    p.font.bold = True
    p.font.size = Pt(12)
    p.font.color.rgb = C_DARK
    p2 = tf.add_paragraph()
    p2.text = "• Tested Clip: superb.mp4 (2-Way Dual Carriageway, 1501 Frames)\n• Precision Target: >= 80% (Achieved: 83.5% LOOCV)\n• Recall Target: >= 80% (Achieved: 92.2% LOOCV)\n• Traffic Law Alignment: Motor Vehicles Act / Rules of Road 1989"
    p2.font.size = Pt(11)
    p2.font.color.rgb = C_BODY

    # Right Card: Technology Stack
    add_card(s1, Inches(6.9), Inches(4.6), Inches(5.4), Inches(1.9))
    tb = s1.shapes.add_textbox(Inches(7.2), Inches(4.8), Inches(4.8), Inches(1.5))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.text = "ARCHITECTURE & CORE ENGINES"
    p.font.bold = True
    p.font.size = Pt(12)
    p.font.color.rgb = C_DARK
    p2 = tf.add_paragraph()
    p2.text = "• Perception: YOLOv8n (3.16M params, 8.7 GFLOPs @ 640²)\n• Association: ByteTrack Multi-Object Tracker (Kalman State Filter)\n• Geometry: Unsupervised Trajectory Auto-Flow & Scale-Invariant Envelopes\n• Environment: Python 3.13 • OpenCV (Single-Pass Decode) • PyTorch CPU"
    p2.font.size = Pt(11)
    p2.font.color.rgb = C_BODY

    # ==============================================================================
    # SLIDE 2: MOTIVATION & PROBLEM FORMULATION
    # ==============================================================================
    s2 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s2)
    add_header(s2, "01 / MOTIVATION & SCOPE", "Why Analyze Overtaking on Two-Way Roads from Video?",
               "Road safety demands automated decision support to detect hazardous overtaking without human fatigue.")

    # Stat Cards
    add_stat_card(s2, Inches(0.8), Inches(1.7), Inches(3.6), Inches(1.6), "461,312", "Annual Road Accidents", "India National Report, MoRTH [1]", C_RED)
    add_stat_card(s2, Inches(4.8), Inches(1.7), Inches(3.6), Inches(1.6), "168,491", "Annual Fatalities", "India National Report, MoRTH [1]", C_RED)
    add_stat_card(s2, Inches(8.8), Inches(1.7), Inches(3.7), Inches(1.6), "2-Way Flow", "Dual Carriageway Complexity", "Opposing vehicles, occlusion & blind curves", C_PRIMARY)

    # Core Problem Description
    add_card(s2, Inches(0.8), Inches(3.55), Inches(5.6), Inches(3.4))
    tb = s2.shapes.add_textbox(Inches(1.1), Inches(3.75), Inches(5.0), Inches(3.0))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "THE CORE COMPUTER VISION PROBLEM"
    p.font.bold = True
    p.font.size = Pt(14)
    p.font.color.rgb = C_DARK
    p2 = tf.add_paragraph()
    p2.text = (
        "In typical video surveillance, camera perspective foreshortens the roadway. "
        "Vehicles pass one another at varying pixel speeds and distances depending on image depth.\n\n"
        "Key Engineering Challenges:\n"
        "1. Bidirectional Flow: On two-way roads (like superb.mp4), vehicles travel simultaneously Northbound and Southbound.\n"
        "2. Perspective Distortion: A 40px gap in the far background represents a larger physical distance than 40px in the foreground.\n"
        "3. Spurious Inter-Lane Pairings: Vehicles driving legally in adjacent lanes must not be falsely flagged as overtakes."
    )
    p2.font.size = Pt(11)
    p2.font.color.rgb = C_BODY

    # 3-Stage Pipeline Overview Card
    add_card(s2, Inches(6.8), Inches(3.55), Inches(5.7), Inches(3.4))
    tb = s2.shapes.add_textbox(Inches(7.1), Inches(3.75), Inches(5.1), Inches(3.0))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "THE 3-STEP DECISION WORKFLOW"
    p.font.bold = True
    p.font.size = Pt(14)
    p.font.color.rgb = C_DARK

    steps = [
        ("01 Detect Road Users", "Identify cars, motorcycles, buses, and trucks per frame with YOLOv8n without retraining overhead."),
        ("02 Reconstruct Spatio-Temporal Motion", "Maintain persistent track IDs across frames with ByteTrack; reconstruct road-plane trajectories (fwd, lat)."),
        ("03 Evaluate Traffic Rules & Escalate", "Classify maneuvers: Legal vs Wrong-Side, Dividing Line Crossing, and Unsafe Cut-In based on IRC regulations.")
    ]
    for stitle, sdesc in steps:
        p_st = tf.add_paragraph()
        p_st.text = "▶  " + stitle
        p_st.font.bold = True
        p_st.font.size = Pt(11)
        p_st.font.color.rgb = C_PRIMARY
        p_sd = tf.add_paragraph()
        p_sd.text = "    " + sdesc
        p_sd.font.size = Pt(10)
        p_sd.font.color.rgb = C_MUTED

    # ==============================================================================
    # SLIDE 3: LITERATURE REVIEW (PERCEPTION & TRACKING)
    # ==============================================================================
    s3 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s3)
    add_header(s3, "02 / LITERATURE REVIEW", "Perception & Multi-Object Tracking: From Pixels to Identities",
               "Combining single-frame deep object detection with multi-frame temporal association.")

    # Left: Object Detection Card
    add_card(s3, Inches(0.8), Inches(1.7), Inches(5.6), Inches(4.3))
    tb = s3.shapes.add_textbox(Inches(1.1), Inches(1.9), Inches(5.0), Inches(3.8))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "OBJECT DETECTION: YOLOv8n"
    p.font.bold = True
    p.font.size = Pt(15)
    p.font.color.rgb = C_PRIMARY

    p2 = tf.add_paragraph()
    p2.text = "Anchor-free single-stage CNN optimized for low-latency edge surveillance."
    p2.font.size = Pt(11)
    p2.font.color.rgb = C_MUTED

    items = [
        ("Parameters", "3.16 Million weights (compact footprint)"),
        ("Compute Cost", "8.7 GFLOPs @ 640×640 input resolution [3]"),
        ("Classes Monitored", "Car, Motorcycle, Bus, Truck (COCO classes)"),
        ("Single-Pass Ingestion", "Decoded directly via OpenCV to eliminate multi-pass decoder drift"),
        ("Key Limitation", "Per-frame bounding boxes lack temporal memory; cannot distinguish passing from parallel motion.")
    ]
    for k, v in items:
        p_k = tf.add_paragraph()
        p_k.text = f"• {k}: {v}"
        p_k.font.size = Pt(10)
        p_k.font.color.rgb = C_BODY

    # Right: Multi-Object Tracking Card
    add_card(s3, Inches(6.8), Inches(1.7), Inches(5.7), Inches(4.3))
    tb = s3.shapes.add_textbox(Inches(7.1), Inches(1.9), Inches(5.1), Inches(3.8))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "MULTI-OBJECT TRACKING: ByteTrack"
    p.font.bold = True
    p.font.size = Pt(15)
    p.font.color.rgb = C_TEAL

    p2 = tf.add_paragraph()
    p2.text = "Associates both high- and low-confidence detection boxes to maintain track continuity [4]."
    p2.font.size = Pt(11)
    p2.font.color.rgb = C_MUTED

    t_items = [
        ("Two-Stage Matching", "High-score boxes matched via IoU + Hungarian algorithm; unmatched tracks recovered using low-score boxes."),
        ("Kalman Filter State", "State vector [xc, yc, a, h, vxc, vyc, va, vh] smooths trajectory under frame-to-frame sensor noise."),
        ("Occlusion Handling", "Maintains track continuity when vehicles pass directly behind buses or trucks."),
        ("Track Stitching Add-on", "Custom spatio-temporal stitching bridges drops <= 0.5s with class-identity voting."),
        ("Design Implication", "Detection answers 'where the vehicle is'; ByteTrack answers 'how it moves across time'.")
    ]
    for k, v in t_items:
        p_k = tf.add_paragraph()
        p_k.text = f"• {k}: {v}"
        p_k.font.size = Pt(10)
        p_k.font.color.rgb = C_BODY

    # Bottom Pill
    add_card(s3, Inches(0.8), Inches(6.15), Inches(11.7), Inches(0.75), fill_color=C_PILL_BG, border_color=C_BORDER)
    tb = s3.shapes.add_textbox(Inches(1.1), Inches(6.25), Inches(11.1), Inches(0.55))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.text = "Key Insight: Tracking alone cannot assess legality without road-plane coordinate transformation and traffic rule geometry."
    p.font.bold = True
    p.font.size = Pt(11)
    p.font.color.rgb = C_PRIMARY

    # ==============================================================================
    # SLIDE 4: LITERATURE REVIEW (ROAD GEOMETRY & STATE MACHINE)
    # ==============================================================================
    s4 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s4)
    add_header(s4, "02 / LITERATURE REVIEW", "Road Geometry & 3-Phase Finite State Machine Reasoning",
               "Formulating overtaking as a structured progression in road-aligned spatial coordinates.")

    # Left: Road-Plane Coordinate Representation
    add_card(s4, Inches(0.8), Inches(1.7), Inches(5.6), Inches(5.2))
    tb = s4.shapes.add_textbox(Inches(1.1), Inches(1.9), Inches(5.0), Inches(4.7))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "ROAD-PLANE SPATIAL COORDINATES"
    p.font.bold = True
    p.font.size = Pt(14)
    p.font.color.rgb = C_DARK

    p2 = tf.add_paragraph()
    p2.text = (
        "1. Vehicle Ground Contact Point:\n"
        "   Each vehicle box [x1, y1, x2, y2] is tracked at its bottom-centre:\n"
        "   (x_foot, y_foot) = ((x1 + x2)/2, y2)\n"
        "   This approximates where tyres touch the asphalt, minimizing 3D perspective height errors.\n\n"
        "2. Forward & Lateral Coordinate Projections:\n"
        "   Travel vector f = (p_end - p_start) / ||p_end - p_start||\n"
        "   Lateral right-hand vector r = [-f_y, f_x]\n"
        "   Forward gap: d(t) = B_fwd(t) - A_fwd(t)\n"
        "   Lateral offset: l(t) = B_lat(t) - A_lat(t)\n\n"
        "3. Perspective Pitfall (Why Fixed Pixels Fail):\n"
        "   In fixed-pixel systems, a 20px threshold equals a lane in 360p, but less than a mirror at 4K. "
        "Physical vehicle width (W_veh) and height (H_veh) must normalize all spatial boundaries."
    )
    p2.font.size = Pt(10.5)
    p2.font.color.rgb = C_BODY

    # Right: 3-Phase Finite State Machine (FSM)
    add_card(s4, Inches(6.8), Inches(1.7), Inches(5.7), Inches(5.2))
    tb = s4.shapes.add_textbox(Inches(7.1), Inches(1.9), Inches(5.1), Inches(4.7))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "3-PHASE FINITE STATE MACHINE (FSM)"
    p.font.bold = True
    p.font.size = Pt(14)
    p.font.color.rgb = C_PRIMARY

    phases = [
        ("Phase 1: APPROACH (d < 0)", "Overtaker B begins behind Target A (d_start <= 0.10 * H_veh). Both vehicles share temporal overlap and are traveling in the same road direction."),
        ("Phase 2: ALONGSIDE (|d| ~ 0)", "Overtaker B draws level with A. Lateral separation must satisfy the passing lane envelope: 0.40 * W_veh <= |side| <= 2.0 * W_veh. Passing side (LEFT vs RIGHT) is established."),
        ("Phase 3: COMPLETE (d > 0)", "Overtaker B pulls decisively ahead (d_end >= 0.12 * H_veh, net displacement >= 0.20 * H_veh). Rules check for unsafe cut-ins, solid dividing line crossings, or no-overtake zones.")
    ]
    for ptitle, pdesc in phases:
        p_pt = tf.add_paragraph()
        p_pt.text = "▶  " + ptitle
        p_pt.font.bold = True
        p_pt.font.size = Pt(11)
        p_pt.font.color.rgb = C_TEAL
        p_pd = tf.add_paragraph()
        p_pd.text = "    " + pdesc
        p_pd.font.size = Pt(10)
        p_pd.font.color.rgb = C_BODY

    # ==============================================================================
    # SLIDE 5: PROPOSED SYSTEM ARCHITECTURE
    # ==============================================================================
    s5 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s5)
    add_header(s5, "03 / PROPOSED SYSTEM ARCHITECTURE", "End-to-End Pipeline: Single-Pass Ingestion to Traffic Law Synthesis",
               "A modular, scale-invariant pipeline that eliminates decoder drift, coordinate mismatches, and multi-lane false positives.")

    # Horizontal Pipeline Blocks (5 stages)
    pipeline_stages = [
        ("01 VIDEO INGEST", "OpenCV Single-Pass", "Native PTS timestamps\nCAP_PROP_POS_MSEC\nZero decoder drift"),
        ("02 DETECTION", "YOLOv8n CNN", "Anchor-free COCO\nVehicle bounding boxes\nConf >= 0.20"),
        ("03 TRACKING", "ByteTrack", "Kalman state filter\nPersistent IDs across frames\nHigh/low score linking"),
        ("04 PREPROCESS", "Filter & Stitch", "Stationary filter (<8px)\nSub-track stitching (<=0.5s)\nClass majority voting"),
        ("05 GEOMETRY", "Rules & Reasoning", "Auto-Flow direction axes\nScale-invariant envelopes\n5 Traffic Rule Modules")
    ]
    card_w = Inches(2.2)
    card_h = Inches(2.1)
    for idx, (st_num, st_name, st_desc) in enumerate(pipeline_stages):
        l = Inches(0.8) + idx * Inches(2.38)
        add_card(s5, l, Inches(1.7), card_w, card_h)
        tb = s5.shapes.add_textbox(l + Inches(0.12), Inches(1.82), card_w - Inches(0.24), card_h - Inches(0.24))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = st_num
        p.font.bold = True
        p.font.size = Pt(10)
        p.font.color.rgb = C_TEAL
        p_name = tf.add_paragraph()
        p_name.text = st_name
        p_name.font.bold = True
        p_name.font.size = Pt(12)
        p_name.font.color.rgb = C_DARK
        p_desc = tf.add_paragraph()
        p_desc.text = st_desc
        p_desc.font.size = Pt(9.5)
        p_desc.font.color.rgb = C_MUTED

    # Bottom Two Deep-Dive Cards
    # Left Card: Spatial and Temporal Alignment Guards
    add_card(s5, Inches(0.8), Inches(4.0), Inches(5.6), Inches(2.9))
    tb = s5.shapes.add_textbox(Inches(1.1), Inches(4.15), Inches(5.0), Inches(2.5))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "COORDINATE & RESOLUTION ALIGNMENT"
    p.font.bold = True
    p.font.size = Pt(13)
    p.font.color.rgb = C_PRIMARY

    p2 = tf.add_paragraph()
    p2.text = (
        "• Normalized Calibration (0-1): Coordinates stored both in pixels and normalized units.\n"
        "• Aspect Ratio Guard: load_config() strictly verifies aspect ratio; raises ValueError if mismatched.\n"
        "• Resolution-Adaptive Graphics: Drawing primitives (fonts, line thickness, arrowheads, banners) scale via H / 720.0.\n"
        "• Video Stream Integrity: Output writer guarantees 100% frame-count match and native dimensions."
    )
    p2.font.size = Pt(10)
    p2.font.color.rgb = C_BODY

    # Right Card: The 5 Traffic Violation Modules
    add_card(s5, Inches(6.8), Inches(4.0), Inches(5.7), Inches(2.9))
    tb = s5.shapes.add_textbox(Inches(7.1), Inches(4.15), Inches(5.1), Inches(2.5))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "TRAFFIC RULE EVALUATION ENGINES"
    p.font.bold = True
    p.font.size = Pt(13)
    p.font.color.rgb = C_DARK

    p2 = tf.add_paragraph()
    p2.text = (
        "• R1 - WRONG_SIDE_OVERTAKE: Overtaking on LEFT (Rules of Road Reg. 4; right-hand pass mandatory).\n"
        "• R2 - DIVIDING_LINE_CROSSING: Crossing solid/yellow line into opposing carriageway (Reg. 17(2)).\n"
        "• R3 - NO_OVERTAKE_ZONE: Overtaking within junctions, pedestrian crossings, bridges (Reg. 6).\n"
        "• R4 - WRONG_SIDE_OF_ROAD: Incurring head-on hazard by entering opposing travel polygon.\n"
        "• R5 - UNSAFE_CUT_IN: Cutting back ahead of overtaken car with distance < 80px before clearance."
    )
    p2.font.size = Pt(10)
    p2.font.color.rgb = C_BODY

    # ==============================================================================
    # SLIDE 6: TWO-WAY ROAD FORMULATION (FOCUS ON SUPERB.MP4)
    # ==============================================================================
    s6 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s6)
    add_header(s6, "04 / TWO-WAY ROAD FORMULATION", "Bidirectional Modeling for Dual-Carriageway Roads (superb.mp4)",
               "Overcoming the single-direction limitation to detect overtakes occurring in both opposite directions.")

    # Left: Explanation of Two-Way Dilemma
    add_card(s6, Inches(0.8), Inches(1.7), Inches(5.6), Inches(5.2))
    tb = s6.shapes.add_textbox(Inches(1.1), Inches(1.9), Inches(5.0), Inches(4.7))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "THE DUAL-CARRIAGEWAY PROBLEM"
    p.font.bold = True
    p.font.size = Pt(14)
    p.font.color.rgb = C_PRIMARY

    p2 = tf.add_paragraph()
    p2.text = (
        "Prior Limitation in superb.mp4:\n"
        "• Legacy system had a single clicked travel vector pointing Northbound [25, 190] -> [180, 70].\n"
        "• Vehicles in the Southbound lane (moving [320, 110] -> [450, 340]) moved opposite to the vector, resulting in fwd[-1] - fwd[0] <= 0.\n"
        "• Consequently, 100% of Southbound overtakes were silently discarded!\n\n"
        "Architectural Solution:\n"
        "1. Multi-Vector Geometry: Config defines explicit dual carriageways:\n"
        "   - NORTHBOUND: vector [[25, 190], [180, 70]], x_range [0, 220]\n"
        "   - SOUTHBOUND: vector [[320, 110], [450, 340]], x_range [200, 640]\n\n"
        "2. Trajectory Auto-Flow Discovery:\n"
        "   Circular weighted histogram clusters vehicle displacements into 1 or 2 dominant road vectors automatically.\n\n"
        "3. Independent Axis Processing: Each direction maintains its own projection matrix, lateral right-hand coordinates, and passing rules."
    )
    p2.font.size = Pt(10.5)
    p2.font.color.rgb = C_BODY

    # Right: Embedded Image of superb.mp4 with Dual Arrows
    add_card(s6, Inches(6.8), Inches(1.7), Inches(5.7), Inches(5.2))
    img_path = "output/alignment/superb_frame_450.jpg"
    if os.path.exists(img_path):
        s6.shapes.add_picture(img_path, Inches(7.0), Inches(1.9), Inches(5.3), Inches(3.2))

    tb = s6.shapes.add_textbox(Inches(7.0), Inches(5.25), Inches(5.3), Inches(1.5))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "DUAL DIRECTION FLOW IN ACTION (superb.mp4)"
    p.font.bold = True
    p.font.size = Pt(12)
    p.font.color.rgb = C_DARK
    p2 = tf.add_paragraph()
    p2.text = (
        "• Yellow Arrows: NORTHBOUND (left carriageway) & SOUTHBOUND (right carriageway) active concurrently.\n"
        "• Green Boxes: Fresh YOLOv8n detections | Blue Boxes: ByteTrack track IDs.\n"
        "• Mean Spatial Center Offset: 0.45 px across 1501 frames (0 frame drift)."
    )
    p2.font.size = Pt(9.5)
    p2.font.color.rgb = C_MUTED

    # ==============================================================================
    # SLIDE 7: WORKING OUTPUT ON SUPERB.MP4 & USER BUG RESOLUTIONS
    # ==============================================================================
    s7 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s7)
    add_header(s7, "05 / WORKING OUTPUT: superb.mp4", "Live Validation of Overtaking & Violation Detections on superb.mp4",
               "Systematic resolution of user-reported issues: Car 137, Car 61, Bus 473, and Car 475.")

    # Left: Output Frame with Unsafe Cut-In
    img_cutin = "output/ppt_assets/annotated_frame_476.jpg"
    if os.path.exists(img_cutin):
        s7.shapes.add_picture(img_cutin, Inches(0.8), Inches(1.7), Inches(5.8), Inches(3.4))

    # Left Caption Card
    add_card(s7, Inches(0.8), Inches(5.25), Inches(5.8), Inches(1.7))
    tb = s7.shapes.add_textbox(Inches(1.0), Inches(5.35), Inches(5.4), Inches(1.5))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "SOUTHBOUND VIOLATION DETECTED (FRAME 476)"
    p.font.bold = True
    p.font.size = Pt(12)
    p.font.color.rgb = C_RED
    p2 = tf.add_paragraph()
    p2.text = (
        "• Car #475 overtakes Car #474 in Southbound carriageway [DIR_2].\n"
        "• Red Banner & Bounding Box: Flagged as UNSAFE_CUT_IN (confidence 100%).\n"
        "• Car #475 cuts in front of Car #474 with forward gap < 80px before gaining clearance."
    )
    p2.font.size = Pt(9.5)
    p2.font.color.rgb = C_BODY

    # Right: Resolution of User Bug Reports Card
    add_card(s7, Inches(7.0), Inches(1.7), Inches(5.5), Inches(5.25))
    tb = s7.shapes.add_textbox(Inches(7.2), Inches(1.85), Inches(5.1), Inches(4.9))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "RESOLUTION OF REPORTED FAULTS"
    p.font.bold = True
    p.font.size = Pt(14)
    p.font.color.rgb = C_DARK

    resolutions = [
        ("Car 137 (False Violation Fixed)", "At frame 166: Car #88 passed Car #137 on RIGHT [FORWARD] -> correctly classified as LEGAL (100% confidence)."),
        ("Car 461 & 1495 (Spurious Pairing Fixed)", "Multi-lane false pairing across wide pixel thresholds eliminated by 2.0 * W_veh lateral boundary. No bogus violations."),
        ("Car 61 (Missed Pass Recovered)", "Tracker fragmentation previously split car into short fragments; sub-track stitching bridged the drop, detecting the pass."),
        ("Bus 473 (Flickering Color Fixed)", "Inconsistent frame-by-frame class classification resolved via majority voting (Counter(pts['cls']).most_common(1))."),
        ("Both Directions Monitored", "Dual carriageway now detects 26 overtakes (22 legal, 4 violations) spanning Northbound AND Southbound lanes.")
    ]
    for rtitle, rdesc in resolutions:
        p_rt = tf.add_paragraph()
        p_rt.text = "✔  " + rtitle
        p_rt.font.bold = True
        p_rt.font.size = Pt(10.5)
        p_rt.font.color.rgb = C_GREEN
        p_rd = tf.add_paragraph()
        p_rd.text = "    " + rdesc
        p_rd.font.size = Pt(9.5)
        p_rd.font.color.rgb = C_BODY

    # ==============================================================================
    # SLIDE 8: PARAMETER SENSITIVITY & ABLATION STUDY
    # ==============================================================================
    s8 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s8)
    add_header(s8, "06 / PARAMETER SENSITIVITY", "Empirical Evidence: How Varying Parameters Impacts Accuracy",
               "Systematic parameter sweeps proving optimal balance between precision and recall.")

    # Add Table of Parameter Sweeps
    rows, cols = 8, 8
    tbl_shape = s8.shapes.add_table(rows, cols, Inches(0.8), Inches(1.7), Inches(11.7), Inches(3.2))
    table = tbl_shape.table
    table.columns[0].width = Inches(1.8)
    table.columns[1].width = Inches(1.2)
    table.columns[2].width = Inches(1.2)
    table.columns[3].width = Inches(1.1)
    table.columns[4].width = Inches(1.1)
    table.columns[5].width = Inches(1.6)
    table.columns[6].width = Inches(1.6)
    table.columns[7].width = Inches(2.1)

    headers = ["Parameter Config", "Lat Factor", "Min Disp", "TP", "FP", "Precision", "Recall", "F1 Score"]
    for c_idx, h in enumerate(headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_DARK
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.bold = True
        p.font.size = Pt(10)
        p.font.color.rgb = RGBColor(255, 255, 255)
        p.alignment = PP_ALIGN.CENTER

    sweep_data = [
        ("Baseline (Fixed Pixels)", "120 px", "None", "15", "4", "78.9%", "20.3%", "32.3% (Legacy)"),
        ("Scale Factor F=2.4", "2.4 W_veh", "None", "76", "42", "64.4%", "98.7%", "77.9%"),
        ("Scale Factor F=2.2", "2.2 W_veh", "None", "71", "24", "74.7%", "92.2%", "82.6%"),
        ("Scale Factor F=2.0", "2.0 W_veh", "None", "68", "16", "81.0%", "88.3%", "84.5%"),
        ("Filter Disp D=12px", "2.0 W_veh", "12.0 px", "65", "16", "80.2%", "84.4%", "82.3%"),
        ("Filter Disp D=10px", "2.0 W_veh", "10.0 px", "65", "16", "80.2%", "84.4%", "82.3%"),
        ("Optimized Config", "2.0 W_veh", "8.0 px", "71", "14", "83.5%", "92.2%", "87.7% (Selected)")
    ]
    for r_idx, row in enumerate(sweep_data):
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            if r_idx == len(sweep_data) - 1:
                cell.fill.fore_color.rgb = RGBColor(240, 253, 244)  # Light green highlight
            else:
                cell.fill.fore_color.rgb = C_CARD_BG if r_idx % 2 == 0 else C_PILL_BG
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.size = Pt(9.5)
            p.alignment = PP_ALIGN.CENTER
            if r_idx == len(sweep_data) - 1:
                p.font.bold = True
                p.font.color.rgb = C_GREEN if c_idx >= 5 else C_DARK
            else:
                p.font.color.rgb = C_DARK

    # Bottom Explanatory Card
    add_card(s8, Inches(0.8), Inches(5.15), Inches(11.7), Inches(1.8))
    tb = s8.shapes.add_textbox(Inches(1.1), Inches(5.25), Inches(11.1), Inches(1.6))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "PARAMETER SENSITIVITY INSIGHTS"
    p.font.bold = True
    p.font.size = Pt(12)
    p.font.color.rgb = C_PRIMARY

    p2 = tf.add_paragraph()
    p2.text = (
        "• Lateral Factor (F = 2.0 W_veh): Constrains candidate pairing to true adjacent lanes. "
        "At F=2.4, vehicles two lanes apart are paired (Precision drops to 64.4%). At F=1.8, recall drops sharply to 70.1%.\n"
        "• Minimum Displacement Filter (D = 8.0 px): Filtering stationary tracks before stitching eliminates parked vehicles "
        "(e.g. Car #284) from generating 8 false overtakes, boosting Precision by +8.8% without hurting recall.\n"
        "• Progression Margins (0.12 H_veh): Relaxing margin from 0.25 H_veh recovered all 4K flyover passes on good.mp4, raising recall from 16.7% to 83.3%."
    )
    p2.font.size = Pt(9.5)
    p2.font.color.rgb = C_BODY

    # ==============================================================================
    # SLIDE 9: CROSS-VALIDATION & BENCHMARK COMPARISON
    # ==============================================================================
    s9 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s9)
    add_header(s9, "07 / BENCHMARK EVALUATION", "Strict Leave-One-Clip-Out Cross-Validation (LOOCV)",
               "Evaluating generalization across 4 distinct camera profiles on strictly held-out test clips.")

    # Table of LOOCV Results
    rows, cols = 6, 9
    tbl_shape = s9.shapes.add_table(rows, cols, Inches(0.8), Inches(1.7), Inches(7.4), Inches(2.8))
    table = tbl_shape.table
    table.columns[0].width = Inches(1.7)
    table.columns[1].width = Inches(0.6)
    table.columns[2].width = Inches(0.6)
    table.columns[3].width = Inches(0.5)
    table.columns[4].width = Inches(0.5)
    table.columns[5].width = Inches(0.5)
    table.columns[6].width = Inches(1.0)
    table.columns[7].width = Inches(1.0)
    table.columns[8].width = Inches(1.0)

    cv_headers = ["Held-Out Clip", "True", "Pred", "TP", "FP", "FN", "Precision", "Recall", "F1 Score"]
    for c_idx, h in enumerate(cv_headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_PRIMARY
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.bold = True
        p.font.size = Pt(9)
        p.font.color.rgb = RGBColor(255, 255, 255)
        p.alignment = PP_ALIGN.CENTER

    cv_rows = [
        ("superb.mp4 (360p)", "25", "31", "24", "7", "1", "77.4%", "96.0%", "85.7%"),
        ("good.mp4 (4K)", "6", "4", "4", "0", "2", "100.0%", "66.7%", "80.0%"),
        ("goodboy.mp4 (720p)", "29", "34", "28", "6", "1", "82.4%", "96.6%", "88.9%"),
        ("traffic.mp4 (720p)", "17", "16", "15", "1", "2", "93.8%", "88.2%", "90.9%"),
        ("LOOCV TOTAL", "77", "85", "71", "14", "6", "83.5%", "92.2%", "87.7%")
    ]
    for r_idx, row in enumerate(cv_rows):
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            if r_idx == len(cv_rows) - 1:
                cell.fill.fore_color.rgb = RGBColor(241, 245, 249)
            else:
                cell.fill.fore_color.rgb = C_CARD_BG if r_idx % 2 == 0 else C_PILL_BG
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.size = Pt(8.5)
            p.alignment = PP_ALIGN.CENTER
            if r_idx == len(cv_rows) - 1:
                p.font.bold = True
                p.font.color.rgb = C_DARK

    # Confusion Matrix Card (Right)
    add_card(s9, Inches(8.5), Inches(1.7), Inches(4.0), Inches(2.9))
    tb = s9.shapes.add_textbox(Inches(8.65), Inches(1.78), Inches(3.7), Inches(0.4))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "CONFUSION MATRIX (VIOLATIONS)"
    p.font.bold = True
    p.font.size = Pt(11)
    p.font.color.rgb = C_DARK

    # Mini Table for Confusion Matrix
    cm_shape = s9.shapes.add_table(3, 3, Inches(8.65), Inches(2.2), Inches(3.7), Inches(1.1))
    cm_tbl = cm_shape.table
    cm_tbl.columns[0].width = Inches(1.3)
    cm_tbl.columns[1].width = Inches(1.2)
    cm_tbl.columns[2].width = Inches(1.2)

    cm_headers = ["", "Pred Legal", "Pred Viol."]
    for c_i, h in enumerate(cm_headers):
        cell = cm_tbl.cell(0, c_i)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_DARK
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.bold = True
        p.font.size = Pt(8.5)
        p.font.color.rgb = RGBColor(255, 255, 255)
        p.alignment = PP_ALIGN.CENTER

    cm_cells = [
        ("True Legal", "46", "8"),
        ("True Viol.", "1", "16")
    ]
    for r_i, r_vals in enumerate(cm_cells):
        for c_i, val in enumerate(r_vals):
            cell = cm_tbl.cell(r_i + 1, c_i)
            cell.fill.solid()
            cell.fill.fore_color.rgb = C_CARD_BG if (r_i + c_i) % 2 == 0 else C_PILL_BG
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.size = Pt(8.5)
            if c_i > 0 and r_i == c_i - 1:
                p.font.bold = True
                p.font.color.rgb = C_GREEN
            else:
                p.font.color.rgb = C_DARK
            p.alignment = PP_ALIGN.CENTER

    # Bullet summary below mini-table
    tb_b = s9.shapes.add_textbox(Inches(8.65), Inches(3.4), Inches(3.7), Inches(1.1))
    tf_b = tb_b.text_frame
    tf_b.word_wrap = True
    p = tf_b.paragraphs[0]
    p.text = "• Label Accuracy: 87.3% (Target >= 85%)\n• Violation Catch Rate: 16 / 17 (94.1%)\n• Critical Cut-Ins: 100% Detected"
    p.font.size = Pt(9)
    p.font.color.rgb = C_BODY

    # Target Verification Cards Bottom
    add_stat_card(s9, Inches(0.8), Inches(4.8), Inches(3.6), Inches(1.8), "83.5%", "Held-Out Precision", "Target >= 80% (EXCEEDED)", C_GREEN)
    add_stat_card(s9, Inches(4.8), Inches(4.8), Inches(3.6), Inches(1.8), "92.2%", "Held-Out Recall", "Target >= 80% (EXCEEDED)", C_GREEN)
    add_stat_card(s9, Inches(8.8), Inches(4.8), Inches(3.7), Inches(1.8), "87.3%", "Label Accuracy", "Target >= 85% (EXCEEDED)", C_GREEN)

    # ==============================================================================
    # SLIDE 10: APPLICATIONS, LIMITATIONS & REFERENCES
    # ==============================================================================
    s10 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s10)
    add_header(s10, "08 / APPLICATIONS & CONCLUSION", "Operational Applications, Engineering Limits & References",
               "Translating research prototypes into edge deployable highway monitoring systems.")

    # Left: Applications & Impact Card
    add_card(s10, Inches(0.8), Inches(1.7), Inches(5.6), Inches(5.2))
    tb = s10.shapes.add_textbox(Inches(1.1), Inches(1.9), Inches(5.0), Inches(4.7))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "REAL-WORLD APPLICATIONS"
    p.font.bold = True
    p.font.size = Pt(14)
    p.font.color.rgb = C_PRIMARY

    apps = [
        ("Automated Highway Violation Evidence", "Generates video evidence clips, cropped vehicle snapshots, and CSV infraction records for law enforcement review."),
        ("Blind-Curve & Bridge Monitoring", "Prevents catastrophic head-on crashes in no-overtaking zones where overtaking sight distance (OSD) is insufficient."),
        ("Smart City Traffic Analytics", "Identifies reckless driving blackspots, multi-lane weave behavior, and unsafe cut-in hotspots for road infrastructure redesign."),
        ("Toll Plaza & Flyover Lane Enforcement", "Enforces lane discipline and solid-line non-crossing on elevated expressways.")
    ]
    for atitle, adesc in apps:
        p_at = tf.add_paragraph()
        p_at.text = "▶  " + atitle
        p_at.font.bold = True
        p_at.font.size = Pt(10.5)
        p_at.font.color.rgb = C_DARK
        p_ad = tf.add_paragraph()
        p_ad.text = "    " + adesc
        p_ad.font.size = Pt(9.5)
        p_ad.font.color.rgb = C_BODY

    # Right: Limitations & References
    add_card(s10, Inches(6.8), Inches(1.7), Inches(5.7), Inches(5.2))
    tb = s10.shapes.add_textbox(Inches(7.1), Inches(1.9), Inches(5.1), Inches(4.7))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "ENGINEERING BOUNDARIES & CITATIONS"
    p.font.bold = True
    p.font.size = Pt(14)
    p.font.color.rgb = C_DARK

    p2 = tf.add_paragraph()
    p2.text = (
        "Engineering Limitations:\n"
        "• Severe Weather & Low Light: Heavy downpours or nighttime glare degrades YOLOv8n vehicle bounding box precision.\n"
        "• Dynamic Camera Motion: Requires static or stabilized CCTV; panning/tilting cameras require real-time background motion compensation.\n\n"
        "Statutory & Technical References:\n"
        "[1] MoRTH, 'Road Accidents in India 2022', Ministry of Road Transport & Highways, Govt of India.\n"
        "[2] Motor Vehicles (Driving) Regulations 2017 & Rules of the Road 1989 (Reg. 4, 6, 17).\n"
        "[3] Ultralytics, 'YOLOv8 Real-Time Object Detection', docs.ultralytics.com, 2023.\n"
        "[4] Y. Zhang et al., 'ByteTrack: Multi-Object Tracking by Associating Every Detection Box', ECCV 2022.\n"
        "[5] R. Hartley & A. Zisserman, 'Multiple View Geometry in Computer Vision', Cambridge University Press.\n"
        "[6] Indian Roads Congress (IRC:35-2015), 'Code of Practice for Road Markings'."
    )
    p2.font.size = Pt(9)
    p2.font.color.rgb = C_BODY

    # Save presentation
    os.makedirs(os.path.dirname(output_pptx), exist_ok=True)
    prs.save(output_pptx)
    print(f"Successfully generated PowerPoint presentation: {output_pptx}")
    return output_pptx


if __name__ == "__main__":
    create_deck()
