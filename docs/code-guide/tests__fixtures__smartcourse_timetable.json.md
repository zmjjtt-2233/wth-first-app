# tests/fixtures/smartcourse_timetable.json 逐行说明
对应源文件：`tests/fixtures/smartcourse_timetable.json`（共 77 行，行号从 1 开始）。
| 行号 | 这一行做什么 |
|---:|---|
| 1 | JSON 根对象开始。 |
| 2 | result 字段为 1，表示课表接口返回成功。 |
| 3 | data 对象开始，承载课表实际数据。 |
| 4 | curriculum 对象开始，描述学期与作息配置。 |
| 5 | schoolYear 字段：学年 2026-2027。 |
| 6 | semester 字段：第 1 学期。 |
| 7 | firstWeekDate 字段：第一周起始时间的毫秒时间戳。 |
| 8 | maxWeek 字段：最大周数 18。 |
| 9 | lessonTimeConfigArray 数组开始，列出每节课的起止时间。 |
| 10 | 第 1 节课时间 8:00-8:50。 |
| 11 | 第 2 节课时间 8:50-9:40。 |
| 12 | 第 3 节课时间 10:00-10:50。 |
| 13 | 第 4 节课时间 10:50-11:40。 |
| 14 | 第 5 节课时间 14:00-14:50。 |
| 15 | 第 6 节课时间 14:50-15:40。 |
| 16 | 第 7 节课时间 16:00-16:50。 |
| 17 | 第 8 节课时间 16:50-17:40。 |
| 18 | 第 9 节课时间 19:00-19:50。 |
| 19 | 第 10 节课时间 19:50-20:40。 |
| 20 | 结束 lessonTimeConfigArray 数组。 |
| 21 | 结束 curriculum 对象。 |
| 22 | lessonArray 数组开始，列出具体课程条目。 |
| 23 | 第 1 条课程对象开始。 |
| 24 | lessonId 字段：课程 L1001。 |
| 25 | name 字段：课程名高等数学A。 |
| 26 | displayCourseName 字段：显示名高等数学A。 |
| 27 | dayOfWeek 字段：周一。 |
| 28 | beginNumber 字段：从第 1 节开始。 |
| 29 | length 字段：连上 2 节。 |
| 30 | location 字段：教室教三 201。 |
| 31 | teacherName 字段：教师王老师。 |
| 32 | weeks 字段：第 1-16 周。 |
| 33 | 结束第 1 条课程对象。 |
| 34 | 第 2 条课程对象开始（用于测试重复条目去重）。 |
| 35 | lessonId 同样为 L1001。 |
| 36 | 课程名同样为高等数学A。 |
| 37 | 显示名同样为高等数学A。 |
| 38 | dayOfWeek 同样为周一。 |
| 39 | beginNumber 同样为 1。 |
| 40 | length 同样为 2。 |
| 41 | location 同样为教三 201。 |
| 42 | teacherName 同样为王老师。 |
| 43 | weeks 同样为 1-16。 |
| 44 | 结束第 2 条课程对象（与第 1 条完全重复）。 |
| 45 | 第 3 条课程对象开始。 |
| 46 | lessonId 字段：课程 L1002。 |
| 47 | name 字段：课程名大学英语。 |
| 48 | dayOfWeek 字段：周二。 |
| 49 | beginNumber 字段：从第 3 节开始。 |
| 50 | length 字段：连上 2 节。 |
| 51 | location 字段：教室教一 105。 |
| 52 | teacherName 字段：教师李老师。 |
| 53 | weeks 字段：第 1-16 周。 |
| 54 | 结束第 3 条课程对象。 |
| 55 | 第 4 条课程对象开始。 |
| 56 | lessonId 字段：课程 L1003。 |
| 57 | name 字段：课程名数据结构。 |
| 58 | dayOfWeek 字段：周四。 |
| 59 | beginNumber 字段：从第 5 节开始。 |
| 60 | length 字段：连上 2 节。 |
| 61 | location 字段：教室实验楼 302。 |
| 62 | teacherName 字段：教师张老师。 |
| 63 | weeks 字段：第 1-16 周。 |
| 64 | 结束第 4 条课程对象。 |
| 65 | 第 5 条课程对象开始。 |
| 66 | lessonId 字段：课程 L1004。 |
| 67 | name 字段：课程名高等数学A（不同 lessonId 的同名课程）。 |
| 68 | dayOfWeek 字段：周三。 |
| 69 | beginNumber 字段：从第 7 节开始。 |
| 70 | length 字段：连上 2 节。 |
| 71 | location 字段：教室教三 201。 |
| 72 | teacherName 字段：教师王老师。 |
| 73 | weeks 字段：第 1-16 周。 |
| 74 | 结束第 5 条课程对象。 |
| 75 | 结束 lessonArray 数组。 |
| 76 | 结束 data 对象。 |
| 77 | JSON 根对象结束。 |
