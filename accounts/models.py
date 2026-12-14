"""
Login accounts use Django's built-in User model.

School-specific fields (student number, department, year) live on
academics.Student, which links to User one-to-one. That split keeps
authentication separate from student records.
"""
