import sys
input = sys.stdin.readline

N,M = map(int,input().split())

unlistened = []
unseen = []

for i in range(N):
    name = input().rstrip()
    unlistened.append(name)


for j in range(M):
    name = input().rstrip()
    unseen.append(name)

unlistened = set(unlistened)
unseen = set(unseen)

count = 0
answer = []


if len(unlistened)>= len(unseen):
    for item in unseen:

        if item in unlistened:
            count +=1
            answer.append(item)

else:
    for item in unlistened:
        if item in unseen:
            count +=1
            answer.append(item)


print(count)

answer.sort()

for item in answer:
    print(item)