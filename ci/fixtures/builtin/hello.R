run_smoke_test <- function() {
    values <- c(2, 3, 5)
    stopifnot(sum(values) == 10)
    cat("ZEIBAEL_R_OK\n")
}

run_smoke_test()
