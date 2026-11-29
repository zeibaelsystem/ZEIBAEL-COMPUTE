def run_smoke_test
  numbers = [2, 3, 5]
  abort("Ruby smoke assertion failed") unless numbers.sum == 10
  puts "ZEIBAEL_RUBY_OK"
end

run_smoke_test
