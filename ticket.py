def calculate_ticket_price(age):
    if age<5:
        price=0.00
    elif age>=5 and age<=12:
        price=100.00
    elif age<=59:
        price=150.00
    else:
        price=80.00
    final_price=price
    return final_price
def main():
    print("===movie ticket price details===")
    age=int(input("enter your age:"))
    final_price=calculate_ticket_price(age)
    print("----ticket details---")
    print(f"age  :{age}")
    print(f"final_price:{final_price:.2f}")


main()

