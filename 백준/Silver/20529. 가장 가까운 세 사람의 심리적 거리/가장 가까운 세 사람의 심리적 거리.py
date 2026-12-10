# 테스트케이스 입력
T = int(input().strip())

# 거리 구하는 함수
def dist(a,b):
    cnt = 0
    for i in range(4):
        if a[i] != b[i]:
            cnt +=1

    return cnt


for i in range(T):
    # 심리적 거리

    
    number = int(input().strip())

    people = list(map(str,input().split()))

    # 사람이 33명 이상 있으면, 중복되는 3명이 무조건 있으므로, 0임

    if number > 32:
        print(0)
        continue

    # 32명 이하일 경우에 모든 3명의 조합 (a,b,c) 참조하기

    min_dist = 12 # 세 사람의 거리의 최댓값은 4 + 4 + 4 = 12

    for a in range(number):
        for b in range(a+1,number):
            for c in range(b+1,number):
                total = (dist(people[a] , people[b]) + dist(people[b],people[c]) 
                + dist(people[c],people[a]))

                min_dist = min(min_dist,total)


    print(min_dist)


    
