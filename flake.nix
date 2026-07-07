{
  description = "IRAS IR-data viewer dev shell";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs { inherit system; };

      brukeropus = pkgs.python3Packages.buildPythonPackage {
        pname = "brukeropus";
        version = "1.4.3";
        pyproject = true;

        src = pkgs.fetchFromGitHub {
          owner = "joshduran";
          repo = "brukeropus";
          rev = "v1.4.3";
          hash = "sha256-toeGGEd7qG73MRIplUyxSPz8oxfqo/9RECSUd1cLQIs=";
        };

        build-system = with pkgs.python3Packages; [ setuptools ];
        propagatedBuildInputs = with pkgs.python3Packages; [ numpy ];

        pythonImportsCheck = [ "brukeropus" ];
      };

      python = pkgs.python3.withPackages (ps: [
        ps.wxpython
        ps.scipy
        ps.matplotlib
        ps.plotly
        ps.numpy
        brukeropus
      ]);
    in {
      devShells.${system}.default = pkgs.mkShell {
        packages = [ python ];
      };
    };
}
