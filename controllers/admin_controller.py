from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file
from flask_login import login_required, current_user
from io import StringIO
import csv
from datetime import datetime

from models import db, User, Student, ClassAdmin, Teacher, Course, ClassSection, Enrollment, Attendance, AttendanceSession
from werkzeug.security import generate_password_hash

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.before_request
def require_admin():
    if not current_user.is_authenticated or current_user.role != "admin":
        from flask import redirect, url_for
        return redirect(url_for("auth.login"))


@admin_bp.route("/dashboard")
@login_required
def dashboard():
    # Aggregate stats for quick overview
    total_students = Student.query.count()
    total_teachers = Teacher.query.count()
    total_courses = Course.query.count()
    total_class_admins = ClassAdmin.query.count()
    total_sections = ClassSection.query.count()

    # Recent entities
    recent_students = Student.query.order_by(Student.id.desc()).limit(5).all()
    recent_sections = ClassSection.query.order_by(ClassSection.id.desc()).limit(5).all()

    # Recent attendance
    recent_attendance = Attendance.query.order_by(Attendance.timestamp.desc()).limit(10).all()

    return render_template(
        "admin/dashboard.html",
        total_students=total_students,
        total_teachers=total_teachers,
        total_courses=total_courses,
        total_class_admins=total_class_admins,
        total_sections=total_sections,
        recent_students=recent_students,
        recent_sections=recent_sections,
        recent_attendance=recent_attendance,
    )


# ---- Students CRUD ----
@admin_bp.route("/students")
@login_required
def students_list():
    students = Student.query.all()
    class_admins = {c.id: c.name for c in ClassAdmin.query.all()}
    return render_template("admin/students_list.html", students=students, class_admins=class_admins)


@admin_bp.route("/students/create", methods=["GET", "POST"])
@login_required
def students_create():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        mssv = request.form.get("mssv", "").strip()
        class_admin_id = request.form.get("class_admin_id") or None
        if not name or not mssv:
            flash("Tên và MSSV là bắt buộc", "danger")
            return redirect(url_for("admin.students_create"))
        if Student.query.filter_by(mssv=mssv).first():
            flash("MSSV đã tồn tại", "danger")
            return redirect(url_for("admin.students_create"))
        # Create user with username/password = MSSV
        user = User(username=mssv, role="student", password_hash=generate_password_hash(mssv))
        db.session.add(user)
        db.session.flush()
        st = Student(user_id=user.id, name=name, mssv=mssv, class_admin_id=int(class_admin_id) if class_admin_id else None)
        db.session.add(st)
        db.session.commit()
        flash("Đã tạo sinh viên", "success")
        return redirect(url_for("admin.students_list"))
    class_admins = ClassAdmin.query.all()
    return render_template("admin/student_form.html", class_admins=class_admins, student=None)


@admin_bp.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
@login_required
def students_edit(student_id: int):
    st = Student.query.get_or_404(student_id)
    if request.method == "POST":
        st.name = request.form.get("name", "").strip()
        mssv_new = request.form.get("mssv", "").strip()
        class_admin_id = request.form.get("class_admin_id") or None
        if not st.name or not mssv_new:
            flash("Tên và MSSV là bắt buộc", "danger")
            return redirect(url_for("admin.students_edit", student_id=student_id))
        if mssv_new != st.mssv and Student.query.filter_by(mssv=mssv_new).first():
            flash("MSSV đã tồn tại", "danger")
            return redirect(url_for("admin.students_edit", student_id=student_id))
        # Update linked user username if MSSV changed
        if mssv_new != st.mssv:
            st.user.username = mssv_new
        st.mssv = mssv_new
        st.class_admin_id = int(class_admin_id) if class_admin_id else None
        db.session.commit()
        flash("Đã cập nhật sinh viên", "success")
        return redirect(url_for("admin.students_list"))
    class_admins = ClassAdmin.query.all()
    return render_template("admin/student_form.html", class_admins=class_admins, student=st)


@admin_bp.route("/students/<int:student_id>/delete", methods=["POST"]) 
@login_required
def students_delete(student_id: int):
    st = Student.query.get_or_404(student_id)
    user = st.user
    db.session.delete(st)
    if user and user.role == "student":
        db.session.delete(user)
    db.session.commit()
    flash("Đã xóa sinh viên", "success")
    return redirect(url_for("admin.students_list"))


@admin_bp.route("/students/import", methods=["POST"]) 
@login_required
def students_import():
    file = request.files.get("file")
    if not file:
        flash("Chưa chọn tệp CSV", "danger")
        return redirect(url_for("admin.students_list"))
    count = 0
    reader = csv.DictReader(file.stream.read().decode("utf-8-sig").splitlines())
    for row in reader:
        name = (row.get("name") or row.get("ten") or "").strip()
        mssv = (row.get("mssv") or "").strip()
        class_admin_name = (row.get("class_admin") or row.get("lop_hanh_chinh") or "").strip()
        if not name or not mssv:
            continue
        if Student.query.filter_by(mssv=mssv).first():
            continue
        # ensure class admin exists
        ca = None
        if class_admin_name:
            ca = ClassAdmin.query.filter_by(name=class_admin_name).first()
            if not ca:
                ca = ClassAdmin(name=class_admin_name)
                db.session.add(ca)
                db.session.flush()
        user = User(username=mssv, role="student", password_hash=generate_password_hash(mssv))
        db.session.add(user)
        db.session.flush()
        st = Student(user_id=user.id, name=name, mssv=mssv, class_admin_id=ca.id if ca else None)
        db.session.add(st)
        count += 1
    db.session.commit()
    flash(f"Đã import {count} sinh viên", "success")
    return redirect(url_for("admin.students_list"))


@admin_bp.route("/students/export")
@login_required
def students_export():
    si = StringIO()
    writer = csv.writer(si)
    writer.writerow(["id", "name", "mssv", "class_admin"])
    for s in Student.query.all():
        ca_name = s.class_admin.name if s.class_admin else ""
        writer.writerow([s.id, s.name, s.mssv, ca_name])
    output = si.getvalue().encode("utf-8")
    from flask import Response
    return Response(output, mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=students.csv"})


# ---- Teachers CRUD ----
@admin_bp.route("/teachers")
@login_required
def teachers_list():
    teachers = Teacher.query.all()
    return render_template("admin/teachers_list.html", teachers=teachers)


@admin_bp.route("/teachers/create", methods=["GET", "POST"])
@login_required
def teachers_create():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip() or "password123"
        if not name or not username:
            flash("Tên và tài khoản là bắt buộc", "danger")
            return redirect(url_for("admin.teachers_create"))
        if User.query.filter_by(username=username).first():
            flash("Tài khoản đã tồn tại", "danger")
            return redirect(url_for("admin.teachers_create"))
        user = User(username=username, role="teacher", password_hash=generate_password_hash(password))
        db.session.add(user)
        db.session.flush()
        t = Teacher(user_id=user.id, name=name, email=email or None)
        db.session.add(t)
        db.session.commit()
        flash("Đã tạo giảng viên", "success")
        return redirect(url_for("admin.teachers_list"))
    return render_template("admin/teacher_form.html", teacher=None)


@admin_bp.route("/teachers/<int:teacher_id>/edit", methods=["GET", "POST"])
@login_required
def teachers_edit(teacher_id: int):
    t = Teacher.query.get_or_404(teacher_id)
    if request.method == "POST":
        t.name = request.form.get("name", "").strip()
        t.email = request.form.get("email", "").strip() or None
        username = request.form.get("username", "").strip()
        if not t.name or not username:
            flash("Tên và tài khoản là bắt buộc", "danger")
            return redirect(url_for("admin.teachers_edit", teacher_id=teacher_id))
        if username != t.user.username and User.query.filter_by(username=username).first():
            flash("Tài khoản đã tồn tại", "danger")
            return redirect(url_for("admin.teachers_edit", teacher_id=teacher_id))
        t.user.username = username
        db.session.commit()
        flash("Đã cập nhật giảng viên", "success")
        return redirect(url_for("admin.teachers_list"))
    return render_template("admin/teacher_form.html", teacher=t)


@admin_bp.route("/teachers/<int:teacher_id>/delete", methods=["POST"]) 
@login_required
def teachers_delete(teacher_id: int):
    t = Teacher.query.get_or_404(teacher_id)
    user = t.user
    db.session.delete(t)
    if user and user.role == "teacher":
        db.session.delete(user)
    db.session.commit()
    flash("Đã xóa giảng viên", "success")
    return redirect(url_for("admin.teachers_list"))


# ---- Courses CRUD ----
@admin_bp.route("/courses")
@login_required
def courses_list():
    courses = Course.query.all()
    return render_template("admin/courses_list.html", courses=courses)


@admin_bp.route("/courses/create", methods=["GET", "POST"]) 
@login_required
def courses_create():
    if request.method == "POST":
        code = request.form.get("code", "").strip()
        name = request.form.get("name", "").strip()
        try:
            number_of_sessions = int(request.form.get("number_of_sessions") or 6)
        except Exception:
            number_of_sessions = 6
        if not code or not name:
            flash("Mã và tên học phần bắt buộc", "danger")
            return redirect(url_for("admin.courses_create"))
        if Course.query.filter_by(code=code).first():
            flash("Mã học phần đã tồn tại", "danger")
            return redirect(url_for("admin.courses_create"))
        db.session.add(Course(code=code, name=name, number_of_sessions=number_of_sessions))
        db.session.commit()
        flash("Đã tạo học phần", "success")
        return redirect(url_for("admin.courses_list"))
    return render_template("admin/course_form.html", course=None)


@admin_bp.route("/courses/<int:course_id>/edit", methods=["GET", "POST"]) 
@login_required
def courses_edit(course_id: int):
    c = Course.query.get_or_404(course_id)
    if request.method == "POST":
        code = request.form.get("code", "").strip()
        name = request.form.get("name", "").strip()
        try:
            number_of_sessions = int(request.form.get("number_of_sessions") or c.number_of_sessions or 6)
        except Exception:
            number_of_sessions = c.number_of_sessions or 6
        if not code or not name:
            flash("Mã và tên học phần bắt buộc", "danger")
            return redirect(url_for("admin.courses_edit", course_id=course_id))
        if code != c.code and Course.query.filter_by(code=code).first():
            flash("Mã học phần đã tồn tại", "danger")
            return redirect(url_for("admin.courses_edit", course_id=course_id))
        c.code = code
        c.name = name
        c.number_of_sessions = number_of_sessions
        db.session.commit()
        flash("Đã cập nhật học phần", "success")
        return redirect(url_for("admin.courses_list"))
    return render_template("admin/course_form.html", course=c)


@admin_bp.route("/courses/<int:course_id>/delete", methods=["POST"]) 
@login_required
def courses_delete(course_id: int):
    c = Course.query.get_or_404(course_id)
    db.session.delete(c)
    db.session.commit()
    flash("Đã xóa học phần", "success")
    return redirect(url_for("admin.courses_list"))


# ---- Class Sections + Enrollment ----
@admin_bp.route("/class_sections")
@login_required
def class_sections_list():
    sections = ClassSection.query.all()
    return render_template("admin/class_sections_list.html", sections=sections)


@admin_bp.route("/class_sections/create", methods=["GET", "POST"]) 
@login_required
def class_sections_create():
    teachers = Teacher.query.all()
    courses = Course.query.all()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        course_id = request.form.get("course_id")
        teacher_id = request.form.get("teacher_id")
        if not name or not course_id or not teacher_id:
            flash("Tên lớp, học phần và giảng viên bắt buộc", "danger")
            return redirect(url_for("admin.class_sections_create"))
        db.session.add(ClassSection(name=name, course_id=int(course_id), teacher_id=int(teacher_id)))
        db.session.commit()
        flash("Đã tạo lớp học phần", "success")
        return redirect(url_for("admin.class_sections_list"))
    return render_template("admin/class_section_form.html", section=None, teachers=teachers, courses=courses)


@admin_bp.route("/class_sections/<int:section_id>/edit", methods=["GET", "POST"]) 
@login_required
def class_sections_edit(section_id: int):
    section = ClassSection.query.get_or_404(section_id)
    teachers = Teacher.query.all()
    courses = Course.query.all()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        course_id = request.form.get("course_id")
        teacher_id = request.form.get("teacher_id")
        if not name or not course_id or not teacher_id:
            flash("Tên lớp, học phần và giảng viên bắt buộc", "danger")
            return redirect(url_for("admin.class_sections_edit", section_id=section_id))
        section.name = name
        section.course_id = int(course_id)
        section.teacher_id = int(teacher_id)
        db.session.commit()
        flash("Đã cập nhật lớp học phần", "success")
        return redirect(url_for("admin.class_sections_list"))
    return render_template("admin/class_section_form.html", section=section, teachers=teachers, courses=courses)


@admin_bp.route("/class_sections/<int:section_id>/delete", methods=["POST"]) 
@login_required
def class_sections_delete(section_id: int):
    section = ClassSection.query.get_or_404(section_id)
    db.session.delete(section)
    db.session.commit()
    flash("Đã xóa lớp học phần", "success")
    return redirect(url_for("admin.class_sections_list"))


@admin_bp.route("/class_sections/<int:section_id>/enroll", methods=["GET", "POST"]) 
@login_required
def class_sections_enroll(section_id: int):
    section = ClassSection.query.get_or_404(section_id)
    students = Student.query.all()
    current_ids = {e.student_id for e in Enrollment.query.filter_by(class_section_id=section_id).all()}
    if request.method == "POST":
        selected = request.form.getlist("student_ids")
        selected_ids = {int(x) for x in selected}
        # add new
        for sid in selected_ids - current_ids:
            db.session.add(Enrollment(student_id=sid, class_section_id=section_id))
        # remove unchecked
        for sid in current_ids - selected_ids:
            Enrollment.query.filter_by(student_id=sid, class_section_id=section_id).delete()
        db.session.commit()
        flash("Đã cập nhật danh sách sinh viên", "success")
        return redirect(url_for("admin.class_sections_list"))
    return render_template("admin/enrollment_form.html", section=section, students=students, current_ids=current_ids)


# ---- ClassAdmin minimal CRUD (for select options) ----
@admin_bp.route("/class_admins")
@login_required
def class_admins_list():
    class_admins = ClassAdmin.query.all()
    return render_template("admin/classes_admin_list.html", class_admins=class_admins)


@admin_bp.route("/class_admins/create", methods=["POST"]) 
@login_required
def class_admins_create():
    name = request.form.get("name", "").strip()
    if not name:
        flash("Tên lớp hành chính bắt buộc", "danger")
    else:
        if not ClassAdmin.query.filter_by(name=name).first():
            db.session.add(ClassAdmin(name=name))
            db.session.commit()
            flash("Đã tạo lớp hành chính", "success")
    return redirect(url_for("admin.class_admins_list"))


# ---- Reports ----
@admin_bp.route("/reports/attendance", methods=["GET", "POST"]) 
@login_required
def report_attendance():
    sections = ClassSection.query.all()
    selected_section_id = request.values.get("class_section_id")

    # Prepare report grid data (students × sessions) if a section selected
    report_rows = []
    session_totals = []
    course_total = 0
    selected_section = None

    if selected_section_id:
        selected_section = ClassSection.query.get(int(selected_section_id))
        if selected_section:
            course_total = (selected_section.course.number_of_sessions if selected_section.course and getattr(selected_section.course, 'number_of_sessions', None) else 0)
            # map existing AttendanceSession by session_number
            sessions = AttendanceSession.query.filter_by(class_section_id=selected_section.id).all()
            sess_map = {s.session_number: s for s in sessions} if sessions else {}

            # initialize per-session totals
            session_totals = [{'present': 0, 'absent': 0, 'created': (i in sess_map), 'date': (sess_map[i].session_date.strftime('%d/%m/%Y') if i in sess_map and sess_map[i].session_date else '')} for i in range(1, course_total+1)]

            # get enrolled students
            enrolls = Enrollment.query.filter_by(class_section_id=selected_section.id).all()
            student_ids = [e.student_id for e in enrolls]
            students = Student.query.filter(Student.id.in_(student_ids)).order_by(Student.name).all() if student_ids else []

            for idx, st in enumerate(students, start=1):
                row = {'stt': idx, 'student_id': st.id, 'name': st.name, 'mssv': st.mssv, 'cells': [], 'present_count': 0, 'absent_count': 0}
                for sn in range(1, course_total+1):
                    if sn in sess_map:
                        s = sess_map[sn]
                        # look up attendance record for this student + session
                        att = Attendance.query.filter_by(student_id=st.id, attendance_session_id=s.id).first()
                        if att:
                            st_status = (att.status or '').lower()
                            is_present = st_status.startswith('p') or st_status in ('present', 'present_auto', 'present_manual', 'có mặt', 'co mat')
                            cell = 'có mặt' if is_present else 'vắng'
                        else:
                            # created session but no attendance row -> treat as absent
                            cell = 'vắng'
                        # tally
                        if cell == 'có mặt':
                            row['present_count'] += 1
                            session_totals[sn-1]['present'] += 1
                        else:
                            row['absent_count'] += 1
                            session_totals[sn-1]['absent'] += 1
                        row['cells'].append(cell)
                    else:
                        # session not created yet -> blank
                        row['cells'].append('')
                report_rows.append(row)

    return render_template("admin/report_attendance.html", sections=sections, selected_section_id=selected_section_id, report_rows=report_rows, session_totals=session_totals, course_total=course_total, selected_section=selected_section)


@admin_bp.route("/reports/attendance/export") 
@login_required
def report_attendance_export():
    section_id = request.args.get("class_section_id")
    q = Attendance.query
    if section_id:
        q = q.filter_by(class_section_id=int(section_id))
    records = q.order_by(Attendance.timestamp.desc()).all()

    si = StringIO()
    writer = csv.writer(si)
    writer.writerow(["attendance_id", "student_id", "class_section_id", "timestamp", "status", "source"])
    for r in records:
        writer.writerow([r.id, r.student_id, r.class_section_id, r.timestamp.isoformat(), r.status, r.source])
    output = si.getvalue().encode("utf-8")
    from flask import Response
    return Response(output, mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=attendance_report.csv"})
