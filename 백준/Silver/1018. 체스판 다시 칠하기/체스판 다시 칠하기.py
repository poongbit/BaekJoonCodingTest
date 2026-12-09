import sys

input = sys.stdin.readline # 줄 수가 많을 떄 기본 input() 보다 빠름

N,M = map(int,input().split()) # [패턴] 한 줄에 정수 여러 개 -> map + split

board = [input().strip() for _ in range(N)]
# [패턴] N줄 문자열 -> 리스트 컴프리헨션


# 1. 정답지 두 장 만들기

white_start = [
    "WBWBWBWB",
    "BWBWBWBW",
    "WBWBWBWB",
    "BWBWBWBW",
    "WBWBWBWB",
    "BWBWBWBW",
    "WBWBWBWB",
    "BWBWBWBW"
]

black_start = [
    "BWBWBWBW",
    "WBWBWBWB",
    "BWBWBWBW",
    "WBWBWBWB",
    "BWBWBWBW",
    "WBWBWBWB",
    "BWBWBWBW",
    "WBWBWBWB"
]

min_paint = 64 # 최대로 다 칠해도 64칸

for i in range(N-7):
    for j in range(M-7):
        w_diff = 0   # 정답지 1과 다른 칸 수
        b_diff = 0   # 정답지 2와 다른 칸 수

        # 3. 8*8 안의 64칸을 정답지와 하나씩 비교
        for r in range(8):
            for c in range(8):
                if board[i+r][j+c] != white_start[r][c]:
                    w_diff += 1
                
                if board[i+r][j+c] != black_start[r][c]:
                    b_diff += 1
        
        # 지금까지 나온 것들 중 가장 적은 값 저장
        min_paint = min(min_paint, w_diff, b_diff)
print(min_paint)