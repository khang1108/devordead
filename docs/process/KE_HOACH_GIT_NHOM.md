# Kế hoạch làm việc với Git cho nhóm DevOrDead

Nhóm 4 người: Nguyễn Phúc Khang (24120068), Phạm Minh Trọng (24120151), Hoàng Trọng Nghĩa (24120103), Nguyễn Hoàng Nhật (24120110).

Mục tiêu là lịch sử Git và GitHub thể hiện **đúng** việc từng người làm: mỗi người có commit, Pull Request (PR) và review của chính mình. Giảng viên xem các thứ này để chấm phần làm việc nhóm.

---

## 1. Nguyên tắc (ai cũng phải tuân thủ)

1. **Ai làm thì người đó commit, bằng tài khoản của mình.** Không commit hộ, không sửa tên tác giả hay ngày của commit.
2. **Không ai push thẳng lên `main`.** Mọi thay đổi vào `main` đều đi qua PR, có ít nhất **1 người khác approve** và **CI xanh**.
3. **Mỗi việc là một Issue, một nhánh, một PR.** PR nhỏ (dưới khoảng 400 dòng thay đổi) để review được thật.
4. **Làm chung thì ghi công chung:** thêm dòng `Co-authored-by: Tên <email-github>` ở cuối commit message. Chỉ dùng khi thực sự cùng làm.
5. **Không bao giờ force-push lên `main`, `frontend`, `backend` hay nhánh của người khác.** Trên nhánh của chính mình, nếu cần thì dùng `git push --force-with-lease`.
6. **Không commit bí mật:** file `.env`, khóa API, file CSDL `*.db`, CV đã tải lên. Mỗi người tự tạo `backend/.env` từ `.env.example`; khóa API gửi riêng qua tin nhắn, không đưa lên repo.

---

## 2. Cài đặt một lần (mỗi người tự làm)

```bash
git clone <url-repo> devordead && cd devordead
git config user.name  "Họ Tên Của Bạn"
git config user.email "email-gắn-với-tài-khoản-GitHub@..."   # sai email thì commit không hiện tên bạn trên GitHub
```

Chạy thử dự án theo `backend/README.md` và `frontend/README.md`. Kiểm tra được thì báo lên nhóm:

```bash
cd backend && .venv/bin/pytest -q -m "not docker"
cd ../frontend && npm ci && npm test && npm run build
```

---

## 3. Quy trình cho mỗi công việc

**Bước 1 – Nhận Issue.** Vào tab *Issues* trên GitHub, tự gán Issue cho mình (*Assignees*) và kéo vào cột *In progress* nếu nhóm dùng Project board.

**Bước 2 – Tạo nhánh từ `main` mới nhất.**

```bash
git switch main && git pull
git switch -c feat/12-e2e-playwright       # <loại>/<số-issue>-<mô-tả-ngắn>
```

Các loại nhánh: `feat/` (tính năng), `fix/` (sửa lỗi), `test/` (kiểm thử), `docs/` (tài liệu), `chore/` (cấu hình, dọn dẹp).

**Bước 3 – Commit nhỏ, đúng quy ước.**

```text
feat(frontend): add Playwright E2E for voice practice
fix(backend): reject empty transcript in voice evaluate
test(backend): cover OAuth callback when provider is missing
docs: add user manual for candidate flows
```

Mỗi commit chỉ làm một việc. Viết message bằng tiếng Anh, ở thì hiện tại. Trước khi commit, chạy test của phần mình vừa sửa.

**Bước 4 – Đồng bộ với `main` trước khi mở PR.**

```bash
git fetch origin
git rebase origin/main          # nếu có xung đột: sửa file → git add → git rebase --continue
git push -u origin feat/12-e2e-playwright
```

**Bước 5 – Mở PR vào `main`.** Mô tả PR gồm:

- **Mục đích:** viết `Closes #12` để Issue tự đóng khi merge.
- **Thay đổi chính.**
- **Cách kiểm tra:** lệnh đã chạy và kết quả.
- **Ảnh chụp:** nếu có thay đổi giao diện.

Chọn **Reviewer** theo bảng ở mục 6.

**Bước 6 – Review.** Người review đọc code, chạy thử nếu cần, rồi để lại **ít nhất 1 nhận xét có nội dung**: câu hỏi, góp ý hoặc lý do approve. Không bấm approve suông. Tác giả sửa theo góp ý bằng commit mới trên cùng nhánh.

**Bước 7 – Merge.** Khi đã có approve và CI xanh, **tác giả** bấm *Merge pull request* (chọn *Create a merge commit*), rồi xóa nhánh.

---

## 4. Giai đoạn 0 – Đưa phần đã làm lên `main` (Khang phụ trách)

Nhánh `integrate/fullstack-v1` có thêm 16 commit mới: backend hoàn chỉnh, test, CI, frontend, tài liệu thiết kế và kiểm thử.

1. **Khang:** push nhánh và mở PR `integrate/fullstack-v1 → main`. Trong mô tả, liệt kê các phần chính và kết quả test (backend 88/88, frontend 16/16).
2. **Trọng, Nghĩa, Nhật:** mỗi người review một phần, tối thiểu 2 nhận xét có nội dung mỗi người:
   - **Trọng:** backend (`backend/app/`, `backend/tests/`);
   - **Nghĩa:** tài liệu (`docs/design/`, `docs/submission/003/`);
   - **Nhật:** frontend (`frontend/src/`).
3. Sau khi có approve và CI xanh thì merge.
4. **Khang** bật bảo vệ nhánh `main`: *Settings → Branches → Add rule*. Bật *Require a pull request before merging*, *Require approvals (1)*, *Require status checks to pass* (chọn 3 job CI).
5. **Khang** gắn tag cho các mốc đã nộp. Chọn commit tương ứng bằng `git log`:

   ```bash
   git tag -a v0.1-proposal <commit-đợt-1> -m "Đợt 1: Proposal"
   git tag -a v0.2-design   <commit-đợt-2> -m "Đợt 2: Thiết kế"
   git tag -a v0.3-test     <commit-merge-PR-giai-đoạn-0> -m "Đợt 3: Kiểm thử"
   git push origin --tags
   ```

**Không viết lại các commit đã push lên GitHub** (trên `main`, `frontend`, `backend`, `integrate/fullstack-v1`). Cứ để nguyên; lịch sử từ đây trở đi mới là phần cần đẹp.

---

## 5. Giai đoạn 1 – Danh sách Issue và người phụ trách

Khang tạo các Issue dưới đây trên GitHub, gán người phụ trách và người review, và gắn nhãn (`backend`, `frontend`, `test`, `docs`). Mỗi người có cả việc code lẫn việc tài liệu.

| # | Issue | Phụ trách | Review | Nhánh gợi ý |
|---|---|---|---|---|
| 1 | Viết `README.md` ở thư mục gốc: giới thiệu, kiến trúc, cách chạy toàn hệ thống, tài khoản demo | Nhật | Khang | `docs/1-root-readme` |
| 2 | Tự động hóa E2E bằng Playwright cho 3 luồng chính: nộp bài, luyện giọng nói, phỏng vấn kỹ thuật | Trọng | Nhật | `test/2-e2e-playwright` |
| 3 | Thêm test frontend cho màn hình: Login, Report (React render + mock API) | Nhật | Trọng | `test/3-frontend-screen-tests` |
| 4 | Gửi email đặt lại mật khẩu thật (SMTP qua biến môi trường), thay cho việc ghi link vào log | Nghĩa | Khang | `feat/4-reset-password-email` |
| 5 | Test OAuth (Google/GitHub) với nhà cung cấp giả lập | Nghĩa | Trọng | `test/5-oauth-tests` |
| 6 | Hướng dẫn sử dụng cho ứng viên và quản trị viên, có ảnh chụp màn hình | Nghĩa | Nhật | `docs/6-user-manual` |
| 7 | Kịch bản demo và quay video demo 5–7 phút | Trọng | Nghĩa | `docs/7-demo-script` |
| 8 | Slide thuyết trình cuối kỳ | Khang + cả nhóm | Cả nhóm | `docs/8-slides` |
| 9 | Kiểm tra giao diện responsive (mobile/tablet), sửa lỗi bố cục và chụp ảnh minh chứng | Nhật | Khang | `fix/9-responsive` |
| 10 | Cập nhật báo cáo kiểm thử khi có thêm test từ Issue 2, 3, 5 (`docs/submission/003/build_kiemthu.py`) | Khang | Nghĩa | `docs/10-update-test-report` |

Ghi chú:

- Issue 8 làm chung: mỗi người tự commit phần slide của mình. Nếu ngồi làm cùng một máy thì dùng `Co-authored-by`.
- Thấy thiếu việc thì tạo Issue mới, theo đúng quy trình ở mục 3.

---

## 6. Phân công review (xoay vòng)

| Tác giả PR | Người review chính |
|---|---|
| Khang | Nghĩa |
| Trọng | Nhật |
| Nghĩa | Khang |
| Nhật | Trọng |

Có thể nhờ thêm người thứ hai, nhưng người review chính phải phản hồi trong vòng **24 giờ**.

---

## 7. Thứ tự thực hiện

1. **Ngày 1:** mọi người cài đặt (mục 2). Khang mở PR Giai đoạn 0 (mục 4) và tạo các Issue (mục 5).
2. **Ngày 1–2:** review và merge PR Giai đoạn 0; bật bảo vệ nhánh; gắn tag.
3. **Tuần tiếp theo:** mỗi người làm Issue của mình, **mỗi Issue ít nhất 1 PR**, chia commit nhỏ.
4. **Trước hạn nộp 3 ngày:** chốt tính năng, chỉ còn sửa lỗi và tài liệu. Gắn tag `v1.0-final`.

---

## 8. Xử lý tình huống thường gặp

| Tình huống | Cách làm |
|---|---|
| Commit nhầm lên `main` ở máy mình (chưa push) | `git switch -c feat/x` (mang commit sang nhánh mới), rồi `git switch main && git reset --hard origin/main` |
| Lỡ commit file `.env` (chưa push) | `git rm --cached backend/.env && git commit --amend` |
| Lỡ **push** khóa API | Báo nhóm ngay và **đổi khóa** ở nhà cung cấp. Xóa khỏi lịch sử không đủ, vì khóa đã bị lộ. |
| Xung đột khi rebase | Sửa các đoạn `<<<<<<<`/`>>>>>>>`, chạy test, `git add`, `git rebase --continue`. Không chắc thì `git rebase --abort` và hỏi nhóm. |
| CI đỏ | Mở tab *Actions* xem log, sửa trên cùng nhánh rồi push lại. Không merge khi CI đỏ. |
| PR quá lớn | Tách thành nhiều PR nhỏ, mỗi PR một phần làm xong được. |

---

## 9. Checklist trước khi nộp

- [ ] `main` được bảo vệ; mọi thay đổi sau Giai đoạn 0 đều qua PR có review.
- [ ] Mỗi thành viên có commit và PR do chính mình tạo, và có review cho PR của người khác.
- [ ] Mọi Issue ở mục 5 đã đóng hoặc có ghi chú lý do chưa làm.
- [ ] CI xanh trên `main`.
- [ ] Có tag cho từng đợt nộp và `v1.0-final`.
- [ ] Không có `.env`, khóa API hay file `*.db` trong repo (`git log --all --stat | grep -E "\.env$|\.db$"` không ra kết quả).
- [ ] Tỉ lệ đóng góp ghi trong tài liệu nộp khớp với những gì GitHub thể hiện.
