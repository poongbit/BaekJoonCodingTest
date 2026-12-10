import sys

input = sys.stdin.readline

# 테스트케이스 입력
T = int(input())

# 거리 구하는 함수
def dist(a,b):
    cnt = 0
    for i in range(4):
        if a[i] != b[i]:
            cnt +=1

    return cnt


for i in range(T):

    # 사람이 33명 이상 있으면, 중복되는 3명이 무조건 있으므로, 0임
    number = int(input())

    if number > 32:
        input()
        print(0)
        continue

    people = input().split()


    # 32명 이하일 경우에 모든 3명의 조합 (a,b,c) 참조하기

    min_dist = 12 # 세 사람의 거리의 최댓값은 4 + 4 + 4 = 12

    for a in range(number):
        pa = people[a]
        for b in range(a+1,number):
            pb = people[b]

            d_ab = dist(pa,pb)

            # 가지치기 (삼각 부등식)

            if d_ab * 2 >= min_dist:
                continue

            for c in range(b+1,number):
                pc = people[c]
                total = d_ab + dist(pb,pc) + dist(pc,pa)

                if total < min_dist:
                    min_dist = total

            if min_dist == 0:
                break

    print(min_dist)

    
