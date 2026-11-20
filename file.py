print("hello")
print("world1")
if True:
    print("okay dis is true")
else:
    print("dis is tre and false")

print("world")

print("world1") 

num = 29

flag = False

if num == 0 or num == 1:
    print(num, "is not a prime number")
elif num > 1:
  
    for i in range(2, num):
        if (num % i) == 0:
            flag = True
            break

    if flag:
        print(num, "is not a prime number")
    else:
        print(num, "is a prime number")
