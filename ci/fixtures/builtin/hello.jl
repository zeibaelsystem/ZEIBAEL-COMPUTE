function run_smoke_test()
    values = [2, 3, 5]
    sum(values) == 10 || error("Julia smoke assertion failed")
    println("ZEIBAEL_JULIA_OK")
end

run_smoke_test()
