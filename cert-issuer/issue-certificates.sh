#!/usr/bin/env bash

SEPOLIA_RPC_URL=$SEPOLIA_RPC_URL cert-issuer -c conf.ini -v

# Generar PDFs
python3 /workspace/cert-issuer/certs_to_pdf.py