FROM alpine:3.23.8
COPY entrypoint.sh /entrypoint.sh
# Git checkouts on some platforms lose the executable bit; set it in the image too.
RUN chmod +x /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]
