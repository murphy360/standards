# The image ci.yml builds with test-docker.yml and image.yml. It takes one file from its build context and runs one
# command, so a build that used the wrong context, or an architecture that cannot run, fails.
FROM alpine:3.25
# CI runs trivy with scan: true on this image; upgrade packages so HIGH findings with a fix are not left behind.
RUN apk upgrade --no-cache
COPY test.sh /opt/fixture/test.sh
RUN uname -m > /opt/fixture/arch
