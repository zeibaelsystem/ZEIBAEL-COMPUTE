use strict;
use warnings;

sub run_smoke_test {
    my $total = 2 + 3 + 5;
    die "Perl smoke assertion failed\n" unless $total == 10;
    print "ZEIBAEL_PERL_OK\n";
}

run_smoke_test();
