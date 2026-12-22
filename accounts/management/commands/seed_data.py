from django.core.management.base import BaseCommand
from accounts.models import User, Student, Employer, AdminProfile
from jobs.models import Job


class Command(BaseCommand):
    help = 'Tạo dữ liệu mẫu cho KGU Job Hub'

    def handle(self, *args, **kwargs):
        # Admin
        if not User.objects.filter(email='admin@kgu.edu.vn').exists():
            admin = User.objects.create_superuser(email='admin@kgu.edu.vn', password='Admin@123', role='admin')
            AdminProfile.objects.create(user=admin, full_name='Quản trị viên Hệ thống')
            self.stdout.write(self.style.SUCCESS('[OK] Created admin@kgu.edu.vn'))

        # Student
        if not User.objects.filter(email='student1@kgu.edu.vn').exists():
            student_user = User.objects.create_user(email='student1@kgu.edu.vn', password='Student@123', role='student')
            Student.objects.create(
                user=student_user,
                full_name='Nguyễn Văn An',
                phone='0901234567',
                student_id='SVKGU20210001',
                major='Công nghệ Thông tin',
                graduation_year=2025,
                gpa=3.5,
                skills='Python, Django, JavaScript, React, SQL',
                bio='Sinh viên CNTT năm 4 Đại học Kiên Giang, đam mê lập trình web và AI.',
                address='Kiên Giang'
            )
            self.stdout.write(self.style.SUCCESS('[OK] Created student1@kgu.edu.vn'))

        # ========== CÔNG TY 1: FPT SOFTWARE ==========
        if not User.objects.filter(email='hr@fpt.com').exists():
            emp_user = User.objects.create_user(email='hr@fpt.com', password='Employer@123', role='employer')
            employer = Employer.objects.create(
                user=emp_user,
                company_name='FPT Software',
                industry='Công nghệ thông tin',
                website='https://fpt.com.vn',
                phone='02462881000',
                address='Tòa nhà FPT, Hà Nội',
                description='FPT Software là công ty phần mềm hàng đầu Việt Nam với 20+ năm kinh nghiệm.',
                is_verified=True,
                contact_person='Nguyễn HR'
            )
            # FPT Jobs
            Job.objects.create(employer=employer, title='Lập trình viên Python/Django', description='Phát triển các ứng dụng web enterprise sử dụng Python và Django framework.\n\nCông việc cụ thể:\n- Xây dựng REST API\n- Tối ưu hóa database\n- Code review và mentoring', requirements='- Tốt nghiệp CNTT hoặc liên quan\n- Thành thạo Python, Django\n- Biết PostgreSQL, Redis\n- Có kinh nghiệm Git', benefits='- Lương cạnh tranh 15-25M\n- Thưởng dự án\n- Bảo hiểm đầy đủ\n- Môi trường quốc tế', location='Hà Nội', job_type='fulltime', salary_min=15000000, salary_max=25000000, slots=3, skills_required='Python, Django, PostgreSQL, REST API, Git', status='active')
            Job.objects.create(employer=employer, title='Frontend Developer (React)', description='Xây dựng giao diện người dùng hiện đại với React và TypeScript.\n\nMô tả:\n- Thiết kế responsive UI\n- Tích hợp APIs\n- Testing và debugging', requirements='- Thành thạo React, TypeScript\n- Biết Tailwind CSS hoặc Material UI\n- Kinh nghiệm REST API', benefits='- Lương 12-20M\n- Remote 2 ngày/tuần\n- Laptop được cấp\n- Đào tạo thường xuyên', location='Hồ Chí Minh', job_type='fulltime', salary_min=12000000, salary_max=20000000, slots=2, skills_required='React, TypeScript, Tailwind CSS, JavaScript', status='active')
            Job.objects.create(employer=employer, title='Thực tập sinh Backend', description='Cơ hội thực tập tuyệt vời cho sinh viên CNTT năm 3-4 để tìm hiểu về phát triển backend enterprise.', requirements='- Sinh viên năm 3-4 CNTT\n- Biết Python hoặc Java\n- Chăm chỉ, ham học hỏi\n- Giao tiếp tốt', benefits='- Phụ cấp 3-5M/tháng\n- Được mentor 1-1\n- Cơ hội nhận việc chính thức\n- Bảo hiểm thực tập', location='Đà Nẵng', job_type='internship', salary_min=3000000, salary_max=5000000, slots=5, skills_required='Python, Java, SQL', status='active')
            Job.objects.create(employer=employer, title='DevOps Engineer', description='Quản lý infrastructure, CI/CD pipeline, và deployment automation cho các dự án enterprise.', requirements='- Kinh nghiệm với Docker, Kubernetes\n- Thành thạo Linux/Unix\n- Biết Jenkins, GitLab CI\n- AWS hoặc Azure', benefits='- Lương 18-30M\n- Làm việc từ xa toàn thời gian\n- Thưởng hiệu suất\n- Training thường xuyên', location='Hà Nội', job_type='fulltime', salary_min=18000000, salary_max=30000000, slots=2, skills_required='Docker, Kubernetes, Linux, Jenkins, AWS', status='active')
            Job.objects.create(employer=employer, title='QA Engineer (Manual & Automation)', description='Đảm bảo chất lượng phần mềm thông qua testing manual và automation.', requirements='- Kinh nghiệm QA 1+ năm\n- Thành thạo Selenium, TestNG\n- Kỹ năng viết test case tốt\n- Tư duy logic mạnh', benefits='- Lương 10-16M\n- Đội ngũ support tốt\n- Cơ hội thăng tiến\n- Bảo hiểm toàn diện', location='Hồ Chí Minh', job_type='fulltime', salary_min=10000000, salary_max=16000000, slots=3, skills_required='Selenium, TestNG, Python, Manual Testing', status='active')
            self.stdout.write(self.style.SUCCESS('[OK] Created FPT Software + 5 jobs'))

        # ========== CÔNG TY 2: VIETTEL DIGITAL ==========
        if not User.objects.filter(email='recruitment@vietteldigital.vn').exists():
            emp_user2 = User.objects.create_user(email='recruitment@vietteldigital.vn', password='Employer@123', role='employer')
            employer2 = Employer.objects.create(
                user=emp_user2,
                company_name='Viettel Digital Services',
                industry='Viễn thông & Công nghệ',
                website='https://vietteldigital.vn',
                phone='0243500500',
                address='Lô E3, Khu công nghiệp Phúc Thọ, Hà Nội',
                description='Viettel Digital Services - Chi nhánh số 1 của Viettel về dịch vụ số và công nghệ.',
                is_verified=True,
                contact_person='Trần Quân HR'
            )
            # Viettel Jobs
            Job.objects.create(employer=employer2, title='Data Scientist', description='Phân tích dữ liệu lớn (Big Data) và xây dựng các mô hình machine learning để tối ưu hóa hệ thống.\n\nNhiệm vụ:\n- Xây dựng predictive models\n- Phân tích dữ liệu customer\n- Tối ưu hóa business processes', requirements='- Thạc sĩ Khoa học dữ liệu hoặc tương đương\n- Thành thạo Python, R, SQL\n- Hiểu biết về Machine Learning\n- Kinh nghiệm với Big Data tools', benefits='- Lương 20-35M\n- Bonus thành tích\n- Bảo hiểm VIP\n- Cơ hội học thêm', location='Hà Nội', job_type='fulltime', salary_min=20000000, salary_max=35000000, slots=2, skills_required='Python, R, Machine Learning, SQL, Hadoop', status='active')
            Job.objects.create(employer=employer2, title='Mobile App Developer (iOS)', description='Phát triển ứng dụng di động cho iOS sử dụng Swift và các framework hiện đại.', requirements='- Kinh nghiệm 2+ năm phát triển iOS\n- Thành thạo Swift, Objective-C\n- Biết REST API integration\n- Có ứng dụng trên App Store', benefits='- Lương 15-25M\n- Thưởng dự án\n- Đồng phục + MacBook\n- Đội ngũ chuyên nghiệp', location='Hà Nội', job_type='fulltime', salary_min=15000000, salary_max=25000000, slots=2, skills_required='Swift, iOS, REST API, Git', status='active')
            Job.objects.create(employer=employer2, title='Cloud Infrastructure Engineer', description='Thiết kế và quản lý hạ tầng cloud để hỗ trợ các dịch vụ số của Viettel.', requirements='- Kinh nghiệm cloud platforms\n- AWS, Azure hoặc GCP\n- Infrastructure as Code\n- Linux/Unix administration', benefits='- Lương 18-28M\n- Remote friendly\n- Đào tạo sertification\n- Thăng tiến nhanh', location='Hồ Chí Minh', job_type='fulltime', salary_min=18000000, salary_max=28000000, slots=2, skills_required='AWS, Azure, Terraform, Linux, Docker', status='active')
            Job.objects.create(employer=employer2, title='Thực tập sinh Networking', description='Hỗ trợ team networking trong việc quản lý mạng và hệ thống viễn thông.', requirements='- Sinh viên năm 3-4 ngành Mạng hoặc CNTT\n- Hiểu cơ bản về networking\n- Kỹ năng communication tốt\n- Mong muốn học hỏi', benefits='- Phụ cấp 4-6M/tháng\n- Mentoring từ experts\n- Tuyển dụng lâu dài\n- Môi trường chuyên nghiệp', location='Hà Nội', job_type='internship', salary_min=4000000, salary_max=6000000, slots=4, skills_required='Networking, Linux, Cisco', status='active')
            self.stdout.write(self.style.SUCCESS('[OK] Created Viettel Digital + 4 jobs'))

        # ========== CÔNG TY 3: TECHCOMBANK ==========
        if not User.objects.filter(email='careers@techcombank.com.vn').exists():
            emp_user3 = User.objects.create_user(email='careers@techcombank.com.vn', password='Employer@123', role='employer')
            employer3 = Employer.objects.create(
                user=emp_user3,
                company_name='Techcombank - Chi nhánh IT',
                industry='Ngân hàng & Fintech',
                website='https://techcombank.com.vn',
                phone='0243822888',
                address='Tòa nhà Techcombank, 191 Bà Triệu, Hà Nội',
                description='Techcombank - Ngân hàng hàng đầu Việt Nam với technology stack hiện đại.',
                is_verified=True,
                contact_person='Lê Minh HR'
            )
            # Techcombank Jobs
            Job.objects.create(employer=employer3, title='Full Stack Developer (Java + React)', description='Phát triển các ứng dụng web/mobile banking sử dụng Java backend và React frontend.', requirements='- Kinh nghiệm 3+ năm full-stack\n- Thành thạo Java, Spring Boot\n- React hoặc Vue.js\n- SQL Server hoặc Oracle', benefits='- Lương 20-30M\n- Bonus dự án\n- BHXH, BHYT, BHNT\n- Làm 5 ngày/tuần', location='Hà Nội', job_type='fulltime', salary_min=20000000, salary_max=30000000, slots=3, skills_required='Java, Spring Boot, React, SQL, REST API', status='active')
            Job.objects.create(employer=employer3, title='Cybersecurity Specialist', description='Đảm bảo an toàn thông tin cho hệ thống ngân hàng, phòng chống mối đe dọa mạng.', requirements='- Chứng chỉ security (CISSP, CEH)\n- Kinh nghiệm penetration testing\n- Hiểu biết về blockchain/crypto\n- Linux security administration', benefits='- Lương 25-40M\n- Bonus thưởng cao\n- Đào tạo liên tục\n- Cơ hội quốc tế', location='Hà Nội', job_type='fulltime', salary_min=25000000, salary_max=40000000, slots=2, skills_required='Cybersecurity, Linux, Penetration Testing, Encryption', status='active')
            Job.objects.create(employer=employer3, title='Database Administrator', description='Quản lý, bảo trì và tối ưu hóa các cơ sở dữ liệu của hệ thống ngân hàng.', requirements='- Kinh nghiệm DBA 2+ năm\n- Oracle, SQL Server\n- Backup & Recovery\n- Performance tuning', benefits='- Lương 16-24M\n- Support 24/7\n- Đào tạo specialized\n- Bảo hiểm cao', location='Hà Nội', job_type='fulltime', salary_min=16000000, salary_max=24000000, slots=2, skills_required='Oracle, SQL Server, Linux, Backup', status='active')
            self.stdout.write(self.style.SUCCESS('[OK] Created Techcombank + 3 jobs'))

        # ========== CÔNG TY 4: CHOTOT ONLINE ==========
        if not User.objects.filter(email='jobs@chotot.com').exists():
            emp_user4 = User.objects.create_user(email='jobs@chotot.com', password='Employer@123', role='employer')
            employer4 = Employer.objects.create(
                user=emp_user4,
                company_name='Chotot.com - Marketplace Vietnam',
                industry='E-commerce & Marketplace',
                website='https://chotot.com',
                phone='0287109999',
                address='Tòa nhà Chotot, Đường Trần Hưng Đạo, Hồ Chí Minh',
                description='Chotot.com - Sàn thương mại điện tử số 1 Việt Nam cho giao dịch C2C.',
                is_verified=True,
                contact_person='Đỗ Huy HR'
            )
            # Chotot Jobs
            Job.objects.create(employer=employer4, title='Backend Engineer (Go/Rust)', description='Xây dựng microservices backend scalable cho platform marketplace khổng lồ.', requirements='- Kinh nghiệm 3+ năm backend\n- Go hoặc Rust\n- Docker, Kubernetes\n- Microservices architecture', benefits='- Lương 18-32M\n- Stock options\n- Làm việc từ xa\n- Thưởng lớn', location='Hồ Chí Minh', job_type='fulltime', salary_min=18000000, salary_max=32000000, slots=4, skills_required='Go, Rust, Docker, Kubernetes, Microservices', status='active')
            Job.objects.create(employer=employer4, title='Product Manager', description='Quản lý sản phẩm, phát triển tính năng mới và tối ưu UX cho marketplace.', requirements='- Kinh nghiệm PM 2+ năm\n- Hiểu biết marketplace business\n- Kỹ năng analysis dữ liệu\n- Leadership tốt', benefits='- Lương 15-25M\n- Bonus tương tác\n- Flexible hours\n- Văn phòng đẹp', location='Hồ Chí Minh', job_type='fulltime', salary_min=15000000, salary_max=25000000, slots=2, skills_required='Product Management, Data Analysis, Business Strategy', status='active')
            Job.objects.create(employer=employer4, title='Machine Learning Engineer', description='Phát triển recommendation engine, search ranking, fraud detection cho marketplace.', requirements='- Thạc sĩ ML/AI hoặc tương đương\n- Python, TensorFlow, PyTorch\n- Big Data processing\n- Kinh nghiệm recommendation systems', benefits='- Lương 22-38M\n- Research allowance\n- Conference attendance\n- Bonus hiệu suất', location='Hồ Chí Minh', job_type='fulltime', salary_min=22000000, salary_max=38000000, slots=2, skills_required='Python, TensorFlow, Machine Learning, Big Data', status='active')
            Job.objects.create(employer=employer4, title='Thực tập sinh Frontend', description='Hỗ trợ team frontend trong phát triển giao diện marketplace chotot.com.', requirements='- Sinh viên CNTT năm 3-4\n- Biết HTML, CSS, JavaScript\n- Có kinh nghiệm React là +\n- Tư duy UX/UI', benefits='- Phụ cấp 3-4M/tháng\n- Học công nghệ mới\n- Tuyển dụng lâu dài\n- Văn phòng gần Landmark 81', location='Hồ Chí Minh', job_type='internship', salary_min=3000000, salary_max=4000000, slots=6, skills_required='HTML, CSS, JavaScript, React', status='active')
            self.stdout.write(self.style.SUCCESS('[OK] Created Chotot.com + 4 jobs'))

        # ========== CÔNG TY 5: SAPO - E-COMMERCE PLATFORM ==========
        if not User.objects.filter(email='hr@sapo.vn').exists():
            emp_user5 = User.objects.create_user(email='hr@sapo.vn', password='Employer@123', role='employer')
            employer5 = Employer.objects.create(
                user=emp_user5,
                company_name='SAPO - Platform SaaS',
                industry='SaaS & E-commerce Solutions',
                website='https://sapo.vn',
                phone='0243789789',
                address='Tòa nhà Sapo Building, Phạm Hùng, Hà Nội',
                description='SAPO - Nền tảng quản lý bán hàng online số 1 Đông Nam Á.',
                is_verified=True,
                contact_person='Vũ Thế HR'
            )
            # Sapo Jobs
            Job.objects.create(employer=employer5, title='Embedded Systems Engineer', description='Phát triển firmware cho các thiết bị IoT và POS tương tích với platform SAPO.', requirements='- Kinh nghiệm embedded C/C++\n- ARM Cortex processors\n- RTOS development\n- Hiểu IoT protocols', benefits='- Lương 16-26M\n- Hardware allowance\n- R&D support\n- Thâu tóm công nghệ mới', location='Hà Nội', job_type='fulltime', salary_min=16000000, salary_max=26000000, slots=2, skills_required='C, C++, Embedded Systems, ARM', status='active')
            Job.objects.create(employer=employer5, title='Solutions Architect', description='Thiết kế giải pháp toàn bộ cho doanh nghiệp e-commerce sử dụng platform SAPO.', requirements='- 5+ năm kinh nghiệm\n- Hiểu e-commerce business\n- Cloud architecture\n- Client management', benefits='- Lương 25-40M\n- Commission cao\n- International travel\n- Executive benefits', location='Hà Nội', job_type='fulltime', salary_min=25000000, salary_max=40000000, slots=2, skills_required='Architecture, E-commerce, Cloud, Business Analysis', status='active')
            Job.objects.create(employer=employer5, title='Thực tập sinh Python Developer', description='Phát triển các tools tự động hóa và integration cho platform SAPO.', requirements='- Sinh viên năm 3-4 CNTT\n- Biết Python, Django\n- Cơ bản về REST API\n- Khám phá công nghệ', benefits='- Phụ cấp 3-4M/tháng\n- Mentor từ seniors\n- Cơ hội nhân viên toàn thời gian\n- Bonus khi hoàn thành dự án', location='Hà Nội', job_type='internship', salary_min=3000000, salary_max=4000000, slots=4, skills_required='Python, Django, REST API', status='active')
            self.stdout.write(self.style.SUCCESS('[OK] Created SAPO + 3 jobs'))

        # ========== CÔNG TY 6: GRAB VIETNAM ==========
        if not User.objects.filter(email='careers@grab.com').exists():
            emp_user6 = User.objects.create_user(email='careers@grab.com', password='Employer@123', role='employer')
            employer6 = Employer.objects.create(
                user=emp_user6,
                company_name='Grab - Southeast Asia',
                industry='On-demand Services & Technology',
                website='https://grab.com',
                phone='0243456789',
                address='Grab Vietnam Office, Hà Nội',
                description='Grab - Ứng dụng super app hàng đầu Đông Nam Á cho gọi xe, giao đồ ăn, thanh toán.',
                is_verified=True,
                contact_person='Ngô Minh HR'
            )
            # Grab Jobs
            Job.objects.create(employer=employer6, title='Site Reliability Engineer (SRE)', description='Đảm bảo uptime 99.99% cho hệ thống Grab phục vụ hàng triệu người dùng.', requirements='- Kinh nghiệp SRE 2+ năm\n- Linux administration\n- Monitoring & observability tools\n- CI/CD pipelines', benefits='- Lương 20-30M\n- On-call allowance\n- Training budget\n- Flexible benefits', location='Hà Nội', job_type='fulltime', salary_min=20000000, salary_max=30000000, slots=2, skills_required='Linux, Kubernetes, Monitoring, CI/CD', status='active')
            Job.objects.create(employer=employer6, title='Android Developer', description='Phát triển ứng dụng Android cho driver, merchant và customer của Grab.', requirements='- Kinh nghiệm Android 2+ năm\n- Kotlin/Java\n- Real-time location features\n- High performance app development', benefits='- Lương 15-28M\n- Relocation package\n- Device allowance\n- Flexible working', location='Hà Nội', job_type='fulltime', salary_min=15000000, salary_max=28000000, slots=3, skills_required='Kotlin, Android, Java, Real-time APIs', status='active')
            self.stdout.write(self.style.SUCCESS('[OK] Created Grab + 2 jobs'))

        self.stdout.write(self.style.SUCCESS('\n' + '='*50))
        self.stdout.write(self.style.SUCCESS('Seed data completed!'))
        self.stdout.write(self.style.SUCCESS('='*50))
        self.stdout.write('Statistics:')
        self.stdout.write(f'   - Employers: {Employer.objects.count()}')
        self.stdout.write(f'   - Jobs: {Job.objects.count()}')
        self.stdout.write(f'   - Students: {Student.objects.count()}')
        self.stdout.write('\nDemo accounts:')
        self.stdout.write('   Admin: admin@kgu.edu.vn / Admin@123')
        self.stdout.write('   Student: student1@kgu.edu.vn / Student@123')
        self.stdout.write('   Employer: hr@fpt.com / Employer@123')
        self.stdout.write('   Employer: recruitment@vietteldigital.vn / Employer@123')
        self.stdout.write('   Employer: careers@techcombank.com.vn / Employer@123')
        self.stdout.write('   Employer: jobs@chotot.com / Employer@123')
        self.stdout.write('   Employer: hr@sapo.vn / Employer@123')
        self.stdout.write('   Employer: careers@grab.com / Employer@123')
