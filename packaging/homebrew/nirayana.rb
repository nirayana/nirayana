# SPDX-License-Identifier: MIT
# Template for nirayana/homebrew-tap. An archive cannot contain its own checksum,
# so replace the placeholder there with the SHA-256 of the 1.2.0 archive.
class Nirayana < Formula
  desc "Planetary positions, chart angles, rise and set times, and eclipses"
  homepage "https://github.com/nirayana/nirayana"
  url "https://github.com/nirayana/nirayana/archive/refs/tags/1.2.0.tar.gz"
  sha256 "0000000000000000000000000000000000000000000000000000000000000000"
  license all_of: ["MIT", "BSD-3-Clause", "CC-BY-4.0"]

  uses_from_macos "swift" => :build
  uses_from_macos "curl"

  deny_network_access!

  def install
    args = std_swift_args
    # The default build system clears the variables that Homebrew's Linux compiler wrapper needs.
    args += ["--build-system", "native"] if OS.linux?
    system "swift", "build", *args, "--product", "nirayana"
    bin.install ".build/release/nirayana"
  end

  def caveats
    <<~EOS
      Positions, rise and set times, and eclipses need a 33 MB data file from JPL:
        nirayana fetch-data
    EOS
  end

  test do
    assert_match version.to_s, shell_output("#{bin}/nirayana --version")
    # Ascendant at Greenwich, J2000.
    output = shell_output("#{bin}/nirayana angles --lat 51.48 --lon 0 --date 2000-01-01 --time 12:00")
    assert_match(/ascendant\s+24\.\d+/, output)
    # Without the data file the tool explains how to get it.
    ENV["XDG_CACHE_HOME"] = testpath
    assert_match "nirayana fetch-data", shell_output("#{bin}/nirayana positions 2>&1", 3)
  end
end
