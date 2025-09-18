#!/usr/bin/env python3
"""
Generate Word Document from HTML Report
"""

try:
    from docx import Document
    from docx.shared import Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.shared import OxmlElement, qn
except ImportError:
    print("Installing python-docx...")
    import subprocess
    import sys
    subprocess.check_call([sys.executable, "-m", "pip", "install", "python-docx"])
    from docx import Document
    from docx.shared import Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH

def create_industrial_training_report():
    """Create a comprehensive Word document for the industrial training report"""
    
    doc = Document()
    
    # Title Page
    title = doc.add_heading('Industrial Training Report', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    subtitle = doc.add_heading('Advanced Electricity Billing Management System', level=1)
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Student details
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run('Submitted by\n').bold = True
    p.add_run('ARBAB RIFFAT SHAHNAWAZ\n').bold = True
    p.add_run('Roll No: 300111323010\n')
    p.add_run('Department: Computer Science and Technology\n')
    p.add_run('Branch: CSE (AI)\n')
    p.add_run('Session: 2025-2026')
    
    doc.add_page_break()
    
    # Certificate placeholder
    doc.add_heading('Certificate by Company/Industry', level=1)
    doc.add_paragraph('[INSERT CERTIFICATE PHOTO HERE - Space reserved for company certificate]')
    doc.add_paragraph('_' * 80)
    
    # Declaration
    doc.add_heading('Declaration by Student', level=1)
    declaration_text = '''I, ARBAB RIFFAT SHAHNAWAZ (Roll: 300111323010), hereby declare that this vocational training report titled "Advanced Electricity Billing Management System" is an authentic record of my work carried out during July–August 2025 at the Energy Infotech Center (CSPDCL), Raipur. The work presented herein has not been submitted to any other institution for the award of any degree/diploma.'''
    doc.add_paragraph(declaration_text)
    doc.add_paragraph('\nSignature: __________________     Date: ____________')
    
    # Acknowledgement
    doc.add_heading('Acknowledgement', level=1)
    ack_text = '''I express my sincere gratitude to Mr. YOGENDRA SAO, Assistant Engineer (Training In-charge), for his constant guidance and support. I also thank the Energy Infotech Center (CSPDCL) for the opportunity, and BIT Durg for facilitating the training. Finally, I acknowledge the support of peers and the developer community.'''
    doc.add_paragraph(ack_text)
    
    doc.add_page_break()
    
    # Abstract
    doc.add_heading('Abstract', level=1)
    abstract_text = '''This project transforms a basic CLI-based electricity billing script into a modern, multi-user, web-based management system built with Flask and MySQL. It includes role-based dashboards (Admin, Bill Generation, Bill Delivery, Customer), real-time bill calculation with configurable tariff slabs, OCR-powered meter reading using OpenCV + Tesseract, alerting, CSV import/export, and a responsive UI using Tailwind CSS. The solution is secure, scalable, and designed for production readiness.'''
    doc.add_paragraph(abstract_text)
    
    # Table of Contents
    doc.add_heading('Table of Contents', level=1)
    toc_items = [
        '1. Cover Pages',
        '2. Inner Pages',
        '3. Abstract',
        '4. List of Tables',
        '5. List of Figures',
        '6. Abbreviations and Nomenclature',
        '7. Chapters I–V',
        '8. References',
        '9. Appendices'
    ]
    
    for item in toc_items:
        doc.add_paragraph(item, style='List Number')
    
    # List of Tables
    doc.add_heading('List of Tables', level=1)
    table = doc.add_table(rows=2, cols=2)
    table.style = 'Table Grid'
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Table No.'
    hdr_cells[1].text = 'Title'
    cells = table.rows[1].cells
    cells[0].text = '1'
    cells[1].text = 'Technology Stack Used in the Project'
    
    # List of Figures
    doc.add_heading('List of Figures', level=1)
    figure_table = doc.add_table(rows=5, cols=2)
    figure_table.style = 'Table Grid'
    fig_hdr = figure_table.rows[0].cells
    fig_hdr[0].text = 'Figure No.'
    fig_hdr[1].text = 'Title'
    
    figures = [
        ('1', 'Customer Dashboard Interface'),
        ('2', 'Bill Estimator Tool'),
        ('3', 'Payment History with Status Indicators'),
        ('4', 'Admin User Management')
    ]
    
    for i, (num, title) in enumerate(figures, 1):
        cells = figure_table.rows[i].cells
        cells[0].text = num
        cells[1].text = title
    
    doc.add_paragraph('\n[INSERT SCREENSHOTS HERE - Space reserved for project screenshots]')
    
    # Abbreviations
    doc.add_heading('Abbreviations and Nomenclature', level=1)
    abbreviations = [
        'OCR: Optical Character Recognition',
        'UI/UX: User Interface / User Experience',
        'API: Application Programming Interface',
        'CSV: Comma-Separated Values',
        'CSPDCL: Chhattisgarh State Power Distribution Company Limited',
        'BIT: Bhilai Institute of Technology'
    ]
    
    for abbrev in abbreviations:
        doc.add_paragraph(abbrev, style='List Bullet')
    
    doc.add_page_break()
    
    # Chapters
    chapters = [
        {
            'title': 'Chapter I: Introduction',
            'content': 'Overview of the entire report and system goals; summary of architecture, stack, and outcomes. This project represents the modernization of electricity billing operations through web technology.'
        },
        {
            'title': 'Chapter II: Formal Training Provided (if applicable)',
            'content': 'Session-wise brief of any classroom training and its relevance. Key takeaways mapped to project needs including system design principles and database optimization.'
        },
        {
            'title': 'Chapter III: Industrial Training',
            'content': '''Objectives:
• Modernize legacy CLI billing workflow into a web system
• Introduce OCR for meter reading and role-based operations

Tools & Technology Used:
Python (Flask), MySQL, OpenCV + Tesseract, Tailwind CSS

Techniques Studied in Different Departments:
System design, DB schema design, OCR processing, UI engineering

Software & Tools Used:
VS Code, MySQL Workbench/CLI, Browser DevTools, Git, Virtualenv

Highlights of Training Exposure (Area, Scope):
End-to-end productization, from backend to UI, with testing and deployment readiness.'''
        },
        {
            'title': 'Chapter IV: Problem Identification / Case Study',
            'content': 'Customer experience and operational efficiency improved by dashboards, alerts, and automation. The system addresses manual billing inefficiencies and enhances transparency.'
        },
        {
            'title': 'Chapter V: Recommendations',
            'content': '''Future enhancements:
• Integrate production payment gateway (Razorpay/Stripe)
• Mobile apps (Android/iOS) for customers/operators
• Analytics and ML forecasting modules for admins
• Real-time notifications and alerts system'''
        }
    ]
    
    for chapter in chapters:
        doc.add_heading(chapter['title'], level=1)
        doc.add_paragraph(chapter['content'])
        doc.add_paragraph('')  # Add spacing
    
    # References
    doc.add_heading('References', level=1)
    references = [
        'Flask Documentation: https://flask.palletsprojects.com/',
        'MySQL Documentation: https://dev.mysql.com/doc/',
        'Tailwind CSS: https://tailwindcss.com/docs',
        'OpenCV Documentation: https://docs.opencv.org/',
        'Tesseract OCR: https://github.com/tesseract-ocr/tesseract'
    ]
    
    for ref in references:
        doc.add_paragraph(ref, style='List Bullet')
    
    # Appendices
    doc.add_heading('Appendices', level=1)
    doc.add_heading('i. Data Sheets (if any)', level=2)
    doc.add_paragraph('[ATTACH DATASHEETS HERE - Space reserved for technical specifications]')
    
    doc.add_heading('ii. Snapshots (if any)', level=2)
    doc.add_paragraph('[INSERT SCREENSHOTS HERE - Space reserved for project snapshots]')
    doc.add_paragraph('_' * 80)
    doc.add_paragraph('Screenshot Placeholder A: [Space for screenshot]')
    doc.add_paragraph('Screenshot Placeholder B: [Space for screenshot]')
    
    # Footer
    doc.add_paragraph('\n' + '_' * 80)
    footer = doc.add_paragraph('Session: 2025-2026 • Report prepared by ARBAB RIFFAT SHAHNAWAZ (Roll: 300111323010)')
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    return doc

if __name__ == "__main__":
    try:
        print("Generating Industrial Training Report...")
        document = create_industrial_training_report()
        
        output_path = "Industrial_Training_Report_ARBAB_RIFFAT_SHAHNAWAZ.docx"
        document.save(output_path)
        
        print(f"✅ Word document successfully created: {output_path}")
        print(f"📄 The report includes all required sections with placeholders for:")
        print("   • Certificate photos")
        print("   • Project screenshots") 
        print("   • Cover page images")
        print("   • Data sheets")
        print("\n🎯 Next steps:")
        print("   1. Open the Word document")
        print("   2. Replace placeholders with actual images")
        print("   3. Add any additional content as needed")
        print("   4. Format and review before submission")
        
    except Exception as e:
        print(f"❌ Error creating Word document: {e}")
        print("💡 Make sure you're in the correct directory and have write permissions")
