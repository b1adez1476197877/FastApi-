import asyncio

async def A():
    print("A开始")
    print("A结束")


async def C():
    print("C开始")
    await B()
    print("C结束")


async def B():
    print("B开始")
    print("B结束")

if __name__ == '__main__':
    asyncio.run(A,B,C)