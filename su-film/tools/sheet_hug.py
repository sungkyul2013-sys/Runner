import sys; sys.path.insert(0, '/home/user/Runner/su-film/tools'); import sheet2
S = '/tmp/claude-0/s/673020358756/scratchpad/renders/'; O = '/home/user/Runner/su-film/review2/'
print(sheet2.sheet(O + 'embrace_compare.jpg', '두 사람의 포옹', [('전 · 어제 보신 시험 그림', S + 's3/E1c.jpg'), ('후 · 2K 본편', S + 'final/M4.jpg')], [
    '1953년 7월 27일 저녁, 포탄 구덩이와 이어진 무너진 참호입니다. 구도와 자세는 그대로 두고 어깨 폭과 튀어나온 옷만 고쳤습니다.',
    '소년의 등 폭을 3~4cm 줄였습니다. 선생의 말려 올라간 목깃은 접어 내리고, 소년의 등에 부풀어 있던 천은 눕혔습니다.',
    '지는 해가 두 사람 뒤 오른쪽에서 연기를 뚫고 들어옵니다. 왼쪽에는 흙막이 널빤지를 새로 세웠습니다.'],
    '실측: 몸이 서로 뚫고 들어간 깊이 0mm, 팔꿈치와 가장 가까운 몸 사이 1.9~6.4cm'))
