use strict;
use warnings;
my $app = "Tein Demo";
my $build = 1;
(my $slug = lc $app) =~ s/[^a-z0-9]+/-/g;
$slug =~ s/^-|-$//g;
print "BuildAPK · $slug-$build.apk\n";
