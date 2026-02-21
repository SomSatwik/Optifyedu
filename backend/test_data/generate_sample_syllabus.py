"""
Generate a sample syllabus PDF for testing SyllabusGuard.

This script creates a realistic syllabus with diverse content to test:
- High confidence questions (directly from syllabus)
- Medium confidence questions (vague/ambiguous)
- Low confidence questions (unrelated topics)
"""

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
import os

def create_sample_syllabus():
    """Create a sample syllabus PDF with diverse content."""
    
    # Create output directory if it doesn't exist
    output_dir = os.path.dirname(os.path.abspath(__file__))
    output_path = os.path.join(output_dir, "sample_syllabus.pdf")
    
    # Create PDF document
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=72,
        leftMargin=72,
        topMargin=72,
        bottomMargin=18
    )
    
    # Container for the 'Flowable' objects
    elements = []
    
    # Define styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor='#1a1a1a',
        spaceAfter=30,
        alignment=TA_CENTER
    )
    heading_style = styles['Heading2']
    normal_style = styles['BodyText']
    
    # Title
    title = Paragraph("CS 301: Data Structures and Algorithms", title_style)
    elements.append(title)
    elements.append(Spacer(1, 12))
    
    # Course Information
    course_info = Paragraph("""
    <b>Instructor:</b> Dr. Sarah Johnson<br/>
    <b>Email:</b> sarah.johnson@university.edu<br/>
    <b>Office Hours:</b> Monday and Wednesday, 2:00 PM - 4:00 PM<br/>
    <b>Location:</b> Engineering Building, Room 305<br/>
    <b>Semester:</b> Fall 2024<br/>
    <b>Credits:</b> 4
    """, normal_style)
    elements.append(course_info)
    elements.append(Spacer(1, 20))
    
    # Course Description
    heading = Paragraph("Course Description", heading_style)
    elements.append(heading)
    description = Paragraph("""
    This course provides a comprehensive introduction to fundamental data structures and algorithms. 
    Students will learn to analyze algorithm efficiency using Big O notation, implement various data 
    structures including arrays, linked lists, stacks, queues, trees, and graphs, and apply algorithmic 
    techniques such as recursion, sorting, and searching. The course emphasizes both theoretical 
    understanding and practical implementation skills.
    """, normal_style)
    elements.append(description)
    elements.append(Spacer(1, 20))
    
    # Learning Objectives
    heading = Paragraph("Learning Objectives", heading_style)
    elements.append(heading)
    objectives = Paragraph("""
    By the end of this course, students will be able to:<br/>
    1. Analyze the time and space complexity of algorithms using Big O notation<br/>
    2. Implement fundamental data structures including arrays, linked lists, stacks, queues, trees, and hash tables<br/>
    3. Apply sorting algorithms such as quicksort, mergesort, and heapsort<br/>
    4. Understand and implement graph algorithms including BFS, DFS, and Dijkstra's algorithm<br/>
    5. Design efficient algorithms for solving computational problems<br/>
    6. Evaluate trade-offs between different data structures and algorithms
    """, normal_style)
    elements.append(objectives)
    elements.append(Spacer(1, 20))
    
    # Grading Policy
    heading = Paragraph("Grading Policy", heading_style)
    elements.append(heading)
    grading = Paragraph("""
    <b>Assignments (40%):</b> Weekly programming assignments due every Friday at 11:59 PM. 
    Late submissions will receive a 10% penalty per day, up to 3 days. No submissions accepted after 3 days.<br/><br/>
    <b>Midterm Exam (25%):</b> Scheduled for October 15, 2024. The exam will cover topics from weeks 1-7, 
    including arrays, linked lists, stacks, queues, and basic sorting algorithms.<br/><br/>
    <b>Final Exam (30%):</b> Scheduled for December 10, 2024. Comprehensive exam covering all course material 
    with emphasis on trees, graphs, and advanced algorithms.<br/><br/>
    <b>Class Participation (5%):</b> Active participation in class discussions and in-class exercises.
    """, normal_style)
    elements.append(grading)
    elements.append(Spacer(1, 20))
    
    # Page break
    elements.append(PageBreak())
    
    # Course Schedule
    heading = Paragraph("Course Schedule", heading_style)
    elements.append(heading)
    schedule = Paragraph("""
    <b>Week 1-2: Introduction and Algorithm Analysis</b><br/>
    Topics: Introduction to data structures, algorithm analysis, Big O notation, asymptotic analysis<br/>
    Reading: Chapter 1-2<br/><br/>
    
    <b>Week 3-4: Arrays and Linked Lists</b><br/>
    Topics: Array operations, dynamic arrays, singly linked lists, doubly linked lists, circular linked lists<br/>
    Reading: Chapter 3<br/>
    Assignment 1 Due: Implement a dynamic array class<br/><br/>
    
    <b>Week 5-6: Stacks and Queues</b><br/>
    Topics: Stack ADT, queue ADT, deque, priority queues, applications of stacks and queues<br/>
    Reading: Chapter 4<br/>
    Assignment 2 Due: Implement stack-based expression evaluator<br/><br/>
    
    <b>Week 7-8: Sorting Algorithms</b><br/>
    Topics: Bubble sort, insertion sort, selection sort, quicksort, mergesort, heapsort, comparison of sorting algorithms<br/>
    Reading: Chapter 5<br/>
    Assignment 3 Due: Implement and compare sorting algorithms<br/>
    <b>Midterm Exam: October 15</b><br/><br/>
    
    <b>Week 9-10: Binary Trees</b><br/>
    Topics: Binary tree structure, tree traversals (inorder, preorder, postorder), binary search trees, 
    AVL trees, tree balancing<br/>
    Reading: Chapter 6<br/>
    Assignment 4 Due: Implement a binary search tree<br/><br/>
    
    <b>Week 11-12: Hash Tables</b><br/>
    Topics: Hash functions, collision resolution (chaining, open addressing), load factor, 
    applications of hash tables<br/>
    Reading: Chapter 7<br/>
    Assignment 5 Due: Implement a hash table with chaining<br/><br/>
    
    <b>Week 13-14: Graphs</b><br/>
    Topics: Graph representations (adjacency matrix, adjacency list), graph traversals (BFS, DFS), 
    shortest path algorithms (Dijkstra's, Bellman-Ford), minimum spanning trees (Kruskal's, Prim's)<br/>
    Reading: Chapter 8<br/>
    Assignment 6 Due: Implement graph algorithms<br/><br/>
    
    <b>Week 15: Advanced Topics and Review</b><br/>
    Topics: Dynamic programming, greedy algorithms, course review<br/>
    Reading: Chapter 9<br/>
    <b>Final Exam: December 10</b>
    """, normal_style)
    elements.append(schedule)
    elements.append(Spacer(1, 20))
    
    # Page break
    elements.append(PageBreak())
    
    # Required Materials
    heading = Paragraph("Required Materials", heading_style)
    elements.append(heading)
    materials = Paragraph("""
    <b>Textbook:</b> "Data Structures and Algorithm Analysis in Java" by Mark Allen Weiss (4th Edition)<br/>
    <b>Programming Language:</b> Java (JDK 11 or higher required)<br/>
    <b>IDE:</b> IntelliJ IDEA or Eclipse (recommended)<br/>
    <b>Online Resources:</b> Course materials will be posted on the university learning management system
    """, normal_style)
    elements.append(materials)
    elements.append(Spacer(1, 20))
    
    # Office Hours and Support
    heading = Paragraph("Office Hours and Support", heading_style)
    elements.append(heading)
    support = Paragraph("""
    <b>Instructor Office Hours:</b> Monday and Wednesday, 2:00 PM - 4:00 PM in Engineering Building, Room 305<br/>
    <b>Teaching Assistant:</b> Michael Chen (michael.chen@university.edu)<br/>
    <b>TA Office Hours:</b> Tuesday and Thursday, 3:00 PM - 5:00 PM in Computer Lab B<br/>
    <b>Study Groups:</b> Students are encouraged to form study groups. A list of study group times and 
    locations will be posted on the course website.
    """, normal_style)
    elements.append(support)
    elements.append(Spacer(1, 20))
    
    # Academic Integrity
    heading = Paragraph("Academic Integrity Policy", heading_style)
    elements.append(heading)
    integrity = Paragraph("""
    All students are expected to adhere to the university's academic integrity policy. Collaboration on 
    assignments is encouraged for learning purposes, but all submitted work must be your own. Copying code 
    from other students or online sources without proper attribution is considered plagiarism and will result 
    in a zero on the assignment and possible disciplinary action. You may discuss concepts and approaches 
    with classmates, but you must write your own code independently.
    """, normal_style)
    elements.append(integrity)
    elements.append(Spacer(1, 20))
    
    # Attendance Policy
    heading = Paragraph("Attendance Policy", heading_style)
    elements.append(heading)
    attendance = Paragraph("""
    Regular attendance is strongly encouraged but not mandatory. However, students are responsible for all 
    material covered in class, including announcements and in-class exercises. If you must miss a class, 
    please notify the instructor in advance and obtain notes from a classmate.
    """, normal_style)
    elements.append(attendance)
    elements.append(Spacer(1, 20))
    
    # Accommodations
    heading = Paragraph("Accommodations for Students with Disabilities", heading_style)
    elements.append(heading)
    accommodations = Paragraph("""
    Students with disabilities who need accommodations should contact the Office of Disability Services 
    at the beginning of the semester. Documentation of disabilities must be provided to the instructor 
    within the first two weeks of class to ensure appropriate accommodations can be arranged.
    """, normal_style)
    elements.append(accommodations)
    
    # Build PDF
    doc.build(elements)
    
    print(f"Sample syllabus PDF created successfully at: {output_path}")
    return output_path

if __name__ == "__main__":
    create_sample_syllabus()
