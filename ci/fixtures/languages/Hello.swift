func runSmokeTest() {
    let values = [2, 3, 5]
    precondition(values.reduce(0, +) == 10, "Swift smoke assertion failed")
    print("ZEIBAEL_SWIFT_OK")
}

runSmokeTest()
